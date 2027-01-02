"""Build the GD13MY Windows CE USB client, settings, and native navigation module."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory

from elftools.elf.elffile import ELFFile
import pefile

from build_ce_minimal import IMAGE_BASE, PAGE, align, import_assembly, native_sections, pe_image
from inspect_ce_pe import inspect, rom_exports
from inspect_firmware import ROOT

DRIVER_API = ('CreateEventW', 'GetLastError', 'EventModify', 'CloseHandle', 'WaitForSingleObject', 'GetTickCount', 'Sleep',
              'OutputDebugStringW')
TLS_API = ('CreateFileW', 'ReadFile', 'LocalAlloc', 'LocalFree',
           'CeGenRandom', 'GetSystemTimeAsFileTime', 'GetFileAttributesW')
VIDEO_API = ('FindWindowW', 'GetForegroundWindow', 'GetDC', 'ReleaseDC', 'StretchDIBits',
             'GetProcessHeap', 'HeapAlloc', 'HeapFree', 'GetDCEx', 'GetClipBox',
             'GetWindow', 'IsWindowVisible', 'GetWindowLongW', 'GetClientRect', 'SendMessageTimeout')
FIELD_DIAG_API = ('GetIdleTime', 'GlobalMemoryStatus')
FIELD_DIAG_FILE_API = ('SetFilePointer', 'WriteFile')
WAVE_PLAYBACK_API = ('waveOutOpen', 'waveOutPrepareHeader', 'waveOutWrite', 'waveOutReset',
                     'waveOutUnprepareHeader', 'waveOutClose', 'InterlockedCompareExchange', 'InterlockedExchange')
WAVE_CAPTURE_API = ('waveInOpen', 'waveInPrepareHeader', 'waveInAddBuffer', 'waveInStart',
                    'waveInReset', 'waveInUnprepareHeader', 'waveInClose')
SESSION_API = ('GetFileAttributesW', 'RegCreateKeyExW', 'RegSetValueExW', 'RegCloseKey', 'RegDeleteKeyW',
               'CreateEventW', 'GetLastError', 'EventModify', 'CloseHandle', 'WaitForSingleObject',
               'WaitForMultipleObjects', 'OutputDebugStringW', 'Sleep')
UI_API = ('CreateSolidBrush', 'CreateFontIndirectW', 'SelectObject', 'DeleteObject', 'FillRect',
          'DrawTextW', 'SetBkMode', 'SetTextColor')
SETTINGS_API = (*UI_API, 'GetFileAttributesW', 'RegCreateKeyExW', 'RegSetValueExW', 'RegCloseKey', 'RegDeleteKeyW',
                'CreateEventW', 'GetLastError', 'EventModify', 'CloseHandle', 'WaitForSingleObject',
                'WaitForMultipleObjects', 'OutputDebugStringW', 'ExitThread', 'CreateFileW', 'ReadFile', 'DeleteFileW',
                'GetModuleHandleW', 'GetDlgItem', 'SendMessageW', 'SetWindowPos', 'EndDialog',
                'DialogBoxIndirectParamW', 'GetCommandLineW', 'SetSystemTime',
                'InvalidateRect', 'ValidateRect', 'GetDCEx', 'ReleaseDC',
                'GetForegroundWindow', 'FindWindowW', 'PostMessageW', 'GetWindowLongW', 'SetWindowLongW',
                'SetTimer', 'CreateThread', 'GetTickCount', 'Sleep')
NATIVE_API = (*SESSION_API, *UI_API, 'GetProcessHeap', 'HeapAlloc', 'HeapFree', 'CreateThread',
              'GetWindow', 'GetParent', 'IsWindow', 'IsWindowVisible', 'GetWindowLongW', 'SetWindowLongW',
              'GetClientRect', 'ClientToScreen', 'ScreenToClient', 'WindowFromPoint', 'GetWindowThreadProcessId', 'SetWindowPos',
              'RegisterClassW', 'GetClassInfoW', 'GetStockObject', 'DefWindowProcW', 'CreateWindowExW',
              'DestroyWindow', 'FindWindowW', 'SendMessageW', 'SetTimer', 'KillTimer',
              'InterlockedIncrement', 'InterlockedDecrement', 'InterlockedExchange', 'InterlockedCompareExchange',
              'InvalidateRect', 'ValidateRect', 'GetDCEx', 'ReleaseDC', 'DeleteFileW', 'GetTickCount')
DRIVER = 'i30usb.dll'
NAVIGATION_MODULE = 'i30nav.dll'

# Experimental code generation presets. The baseline preserves the existing
# ARMv4T/ARM/-Os guest modules and the decoder's decoder-specific -O2 override.
CODEGEN_FLAGS = {
    'armv4t-os': (('-march=armv4t', '-marm', '-Os'), ('-O2',)),
    'armv4t-o2': (('-march=armv4t', '-marm', '-O2'), ()),
    'armv4t-o3': (('-march=armv4t', '-marm', '-O3'), ()),
    'cortex-a8-o2': (('-mcpu=cortex-a8', '-marm', '-mword-relocations', '-O2'), ()),
    'cortex-a8-o3': (('-mcpu=cortex-a8', '-marm', '-mword-relocations', '-O3'), ()),
    # Experimental only: WinCE/Unicorn execution of NEON is not validated as a
    # deployment target. softfp keeps the existing integer-only calling ABI.
    'cortex-a8-neon-o3': (('-mcpu=cortex-a8', '-marm', '-mfpu=neon', '-mfloat-abi=softfp',
                           '-mword-relocations', '-O3'), ()),
}


def export_directory(rva, target, entries):
    module = target.encode('ascii') + b'\0'
    count = len(entries)
    functions, names, ordinals, strings = (rva + offset for offset in (40, 40 + 4 * count,
                                                                       40 + 8 * count, 40 + 10 * count))
    base = struct.pack('<IIHH7I', 0, 0, 0, 0, strings, 1, count, count, functions, names, ordinals)
    text = bytearray(module)
    offsets = []
    for name in entries:
        offsets.append(strings + len(text))
        text += name.encode('ascii') + b'\0'
    return (base + struct.pack(f'<{count}I', *entries.values()) + struct.pack(f'<{count}I', *offsets) +
            struct.pack(f'<{count}H', *range(count)) + text)


def dll_sections(path, sections, target, names):
    pages = defaultdict(list)
    with path.open('rb') as stream:
        elf = ELFFile(stream)
        symbols = elf.get_section_by_name('.symtab')
        entries = {name: symbols.get_symbol_by_name(name)[0]['st_value'] - IMAGE_BASE for name in sorted(names)}
        for section in elf.iter_sections():
            if section['sh_type'] != 'SHT_REL':
                continue
            relocated = elf.get_section(section['sh_info'])
            if relocated.name == '.idata':
                continue  # This builder emits import RVAs and ordinals there.
            if relocated.name not in {kind for kind, _, _ in sections}:
                continue
            data = relocated.data()
            for reloc in section.iter_relocations():
                kind = reloc['r_info_type']
                if kind in (1, 3, 10, 28, 29, 30, 40, 42, 44, 47, 48):
                    continue  # PC-relative branches; Thumb MOVW/MOVT is not used by these -marm builds.
                if kind not in (2, 43):
                    raise ValueError(f'Unrecognized ARM relocation {kind}')
                va = reloc['r_offset']
                offset = va - relocated['sh_addr']
                if kind == 2:
                    addend, = struct.unpack_from('<I', data, offset)
                else:  # R_ARM_MOVW_ABS_NC; R_ARM_MOVT_ABS is skipped as its high half.
                    low, high = struct.unpack_from('<II', data, offset)
                    addend = ((((high >> 4) & 0xf000) | (high & 0xfff)) << 16) | \
                        ((low >> 4) & 0xf000) | (low & 0xfff)
                # Linkers may place a zero-length marker at the end of a section.
                if not any(start <= addend - IMAGE_BASE <= start + len(content)
                           for _, start, content in sections):
                    symbol = symbols.get_symbol(reloc['r_info_sym']).name
                    layout = [(name, hex(start), hex(len(content))) for name, start, content in sections]
                    raise ValueError(f'Absolute relocation target outside the PE image: {addend:#x} '
                                     f'({relocated.name} at {va:#x}, symbol {symbol}, sections {layout})')
                rva = va - IMAGE_BASE
                base_type = 0x3000 if kind == 2 else 0x5000
                pages[rva & -PAGE].append(base_type | (rva % PAGE))
    if not pages:
        raise ValueError(f'{target} has no base relocations')
    reloc_bytes = bytearray()
    for page, items in sorted(pages.items()):
        if len(items) % 2:
            items.append(0)
        reloc_bytes.extend(struct.pack('<II', page, 8 + len(items) * 2))
        reloc_bytes.extend(struct.pack(f'<{len(items)}H', *items))
    start = max(align(rva + len(data), PAGE) for _, rva, data in sections)
    exported = export_directory(start, target, entries)
    return [*sections, ('.edata', start, exported), ('.reloc', align(start + len(exported), PAGE), reloc_bytes)]


FAST_COPY_CALL = '    memcpy(fill, ref, center);\n'
FAST_COPY_BODY = '''    if (center >= 4 && !((u32)ref & 3) && !((u32)fill & 3))
    {
        u32 words = (u32)center >> 2;
        while (words--)
        {
            *(u32*)fill = *(const u32*)ref;
            fill += 4;
            ref += 4;
        }
        center &= 3;
    }
    while (center--)
        *fill++ = *ref++;
'''


def prepare_h264_poc(source, work):
    """Keep type-1 cycle arithmetic and its only uses under one guard."""
    root = work / 'h264_poc_source'
    shutil.copytree(source, root)
    target = root / 'h264bsd_pic_order_cnt.c'
    text = target.read_text(encoding='utf-8')
    block = """            }

            /* step 4 */
            expectedDeltaPicOrderCntCycle = 0;
            for (i = 0; i < sps->numRefFramesInPicOrderCntCycle; i++)
                expectedDeltaPicOrderCntCycle += sps->offsetForRefFrame[i];

            /* step 5 (picOrderCnt used to store expectedPicOrderCnt) */
            /*lint -esym(644,picOrderCntCycleCnt) always initialized */
            /*lint -esym(644,frameNumInPicOrderCntCycle) always initialized */
            if (absFrameNum > 0)
            {"""
    if text.count(block) != 1 or text.count('if (absFrameNum > 0)') != 2:
        raise ValueError('Unexpected type-1 POC source')
    replacement = """
                /* Steps 4-5. No cycle sum is needed for absolute frame zero. */
                expectedDeltaPicOrderCntCycle = 0;
                for (i = 0; i < sps->numRefFramesInPicOrderCntCycle; i++)
                    expectedDeltaPicOrderCntCycle += sps->offsetForRefFrame[i];
"""
    target.write_text(text.replace(block, replacement), encoding='utf-8')
    return root


def prepare_h264_fast_copy(source, work):
    """Copy the h264bsd source tree and specialize only FillRow1's memcpy."""
    root = work / 'h264_fast_source'
    shutil.copytree(source, root)
    target = root / 'h264bsd_reconstruct.c'
    text = target.read_text(encoding='utf-8')
    if text.count(FAST_COPY_CALL) != 1:
        raise ValueError('Unexpected h264bsd FillRow1 source; fast-copy patch not applied')
    target.write_text(text.replace(FAST_COPY_CALL, FAST_COPY_BODY), encoding='utf-8')
    return root


def prepare_h264_neon_chroma(source, work):
    """Add one interior-case dispatch to the local h264bsd build copy."""
    root = work / 'h264_neon_source'
    target = root / 'h264bsd_reconstruct.c'
    relative = target.name
    text = (source / relative).read_text(encoding='utf-8')
    marker = 'void h264bsdInterpolateChromaHorVer('
    split = text.split(marker)
    if len(split) != 2:
        raise ValueError('Unexpected h264bsd diagonal chroma function')
    prelude, body = split
    edge = '    if ((x0 < 0) || ((u32)x0+chromaPartWidth+1 > width) ||'
    if body.split('static void PredictChroma(', 1)[0].count(edge) != 1:
        raise ValueError('Unexpected h264bsd diagonal chroma bounds check')
    dispatch = '''    if (chromaPartWidth == 8 && (chromaPartHeight == 4 || chromaPartHeight == 8) &&
        xFrac && yFrac && x0 >= 0 && y0 >= 0 &&
        (u32)x0 + 8 < width && (u32)y0 + chromaPartHeight < height)
    {
        i30_h264_chroma8_neon(ref + (u32)y0 * width + (u32)x0, predPartChroma, width,
            width * height, chromaPartHeight, xFrac, yFrac);
        return;
    }

'''
    prototype = 'void i30_h264_chroma8_neon(const u8 *, u8 *, unsigned, unsigned, unsigned, unsigned, unsigned);\n\n'
    shutil.copytree(source, root)
    target.write_text(prelude + prototype + marker + body.replace(edge, dispatch + edge, 1), encoding='utf-8')
    return root


def build_library(compiler, source, work, options, name, extra, run_tool):
    units = sorted(source.rglob('*.c'))
    if not units:
        raise ValueError(f'{name} source tree is empty')
    archiver = compiler.with_name(compiler.name.replace('gcc', 'ar'))

    def compile_unit(unit):
        filename = '_'.join(unit.relative_to(source).parts)
        target = work / (name + '_' + filename + '.o')
        run_tool([compiler, *options, '-Wno-error', *extra, '-ffunction-sections', '-fdata-sections',
                  '-c', unit, '-o', target])
        return target.name

    with ThreadPoolExecutor(max_workers=4) as workers:
        objects = list(workers.map(compile_unit, units))
    archive = work / (name + '.a')
    run_tool([archiver, 'rcs', archive.name, *objects])
    return archive


def build_bearssl(compiler, source, work, options, run_tool):
    if not (source / 'inc/bearssl.h').is_file() or not (source / 'LICENSE.txt').is_file():
        raise ValueError('Expected extracted BearSSL release with headers and license')
    platform = ('-DBR_USE_UNIX_TIME=0', '-DBR_USE_WIN32_TIME=0', '-DBR_USE_URANDOM=0', '-DBR_USE_WIN32_RAND=0')
    return build_library(compiler, source / 'src', work, options, 'bearssl',
                         (f'-I{source / "inc"}', f'-I{source / "src"}', *platform), run_tool)


def inset_defines(name, value):
    """Turn a TOP,BOTTOM,LEFT,RIGHT experiment value into compile-time macros."""
    if value is None:
        return ()
    try:
        edges = [int(part, 0) for part in value.split(',')]
    except ValueError as error:
        raise ValueError(f'{name} must be four integers separated by commas') from error
    if len(edges) != 4 or any(edge < 0 or edge > 0xffffffff for edge in edges):
        raise ValueError(f'{name} must be four uint32 values TOP,BOTTOM,LEFT,RIGHT')
    return tuple(f'-DI30_UI_CONFIG_{name}_{key}={edge}U'
                 for key, edge in zip(('TOP', 'BOTTOM', 'LEFT', 'RIGHT'), edges))


def device_identity_header(path):
    """Only public certificate digests and, for CarService, the public CA enter CE."""
    def unique(items):
        if len(dict(items)) != len(items):
            raise ValueError('duplicate identity field')
        return dict(items)
    if path.stat().st_size > 9216:
        raise ValueError('expected small public identity JSON')
    data = json.loads(path.read_text(encoding='ascii'), object_pairs_hook=unique)
    service = type(data) is dict and data.get('service') == 'CarService'
    fields = ('client', 'ca') if service else ('client', 'ca', 'peer')
    if type(data) is not dict or set(data) != set(fields) | ({'service', 'ca_der'} if service else set()):
        raise ValueError('expected client and ca SHA-256 values with peer digest or service CarService and public ca_der hex')
    values = []
    for name in fields:
        value = data[name]
        if type(value) is not str or len(value) != 64 or any(
                ch not in '0123456789abcdefABCDEF' for ch in value):
            raise ValueError('invalid public SHA-256 value')
        values.append(bytes.fromhex(value))
    if len(set(values)) != len(fields) or bytes(32) in values:
        raise ValueError('distinct nonzero credential fingerprints required')
    mode = ''
    if service:
        der = bytes.fromhex(data['ca_der'])
        if not 1 <= len(der) <= 4096 or sha256(der).digest() != values[1]:
            raise ValueError('public CA does not match enrollment')
        from cryptography import x509
        root = x509.load_der_x509_certificate(der)
        if not root.extensions.get_extension_for_class(x509.BasicConstraints).value.ca:
            raise ValueError('CA certificate required')
        mode = '#define OASIS_CARSERVICE 1\nstatic const unsigned char oasis_root[]={' + ','.join(map(str, der)) + '};\n'
    return mode + ''.join('static const unsigned char oasis_' + k + '[32]={' +
                   ','.join(map(str, v)) + '};\n' for k, v in zip(fields, values))


def build(compiler, output, bearssl_source=None, h264_source=None, virtual_lcd_bench=False,
          video_format='bgra', codegen='armv4t-os', h264_profile=False, h264_fast_copy=False,
          aoa_model='Android Auto', aoa_version='1.0', aoa_manufacturer='i30 Research',
          ui_config_experiment=False, ui_config_discovery=False,
          ui_config_margins=None, ui_config_content=None, ui_config_stable=None,
          local_mtls_test=False, custom_peer_validation=None, custom_key_type='all', aa_diagnostics=False,
          night_sensor=False, audio_playback=False, audio_capture=False, neon_bgra=False,
          h264_neon_chroma=False, directdraw_output=False, video_decoder='h264bsd', neon_uyvy=False,
          neon_bgra_opt_in=False, runtime_acceleration=False, field_accel_detail=False,
          settings_only=False, rom_evidence=None, video_fast_poll=False, device_build=False, video_batch_read=False,
          video_worker=False, vid1_known_stream=False, worker_exchange=False, bt_screen_only=False,
          paired_uyvy=False, ddraw_recheck=False, vid1_stock_stream=False, _phone_header=None, _stream23=False,
          guidance_trial=False, usb_guidance=False, playback_four=False, join_20=False, pair_multiblock=False, media_burst=False, bounded_exit=False, return_probe=False,
          device_identity=None, pcm_window=False, contact_release=False, media_rejoin=False, ordered_return=False, prompt_gap=False, a009=False, music_head=False, drain_trial=False, pcm_span_trial=False, dev47=False, dev48=False, dev49=False, audio50=None, device_route_status=False,
          _pc_a010_sw=False, _pc_split190=False, _pc_idle191=False, _pc_packet196=False,
          _pc_reserve205=False, _pc_cadence206=False, _pc_map_handoff=False, _protected_key=False):
    if _protected_key and not (_pc_map_handoff and device_build and device_identity is not None):
        raise ValueError('protected storage requires the enrolled A011 profile')
    if _pc_map_handoff and not (_pc_reserve205 and not _pc_cadence206 and bounded_exit and
                                contact_release and device_identity is not None and video_decoder == 'h264bsd'):
        raise ValueError('A011 map handoff requires the bound SW receiver and guarded display')
    if _pc_cadence206 and not (_pc_reserve205 and media_burst):
        raise ValueError('Fragment cadence requires route reserve and burst scheduling')
    if _pc_reserve205 and not (_pc_packet196 and playback_four):
        raise ValueError('Route reserve requires the isolated packet worker and four base headers')
    if _pc_packet196 and not _pc_idle191:
        raise ValueError('isolated split worker required for packet-size trial')
    if _pc_idle191 and not _pc_split190:
        raise ValueError('Guide idle release requires the isolated split profile')
    if _pc_split190 and not _pc_a010_sw:
        raise ValueError('Split guidance requires the A010 PC software comparison')
    if _pc_a010_sw and not (dev49 and audio50 == 'focus57' and device_route_status and
                            prompt_gap and ordered_return and directdraw_output):
        raise ValueError('A010 codecs require the complete isolated route and focus worker')
    profile = None
    if device_identity is not None:
        if not device_build or not bearssl_source or settings_only or local_mtls_test or custom_peer_validation:
            raise ValueError('identity requires standard device TLS')
        profile = device_identity_header(device_identity)
    focus57 = audio50 == 'focus57'
    if focus57:
        audio50 = 'retire56'  # identical paired modules except media focus
    if return_probe and not bounded_exit:
        raise ValueError('Return probe requires paired bounded exit')
    if bounded_exit and not (device_build and runtime_acceleration and video_worker and not settings_only):
        raise ValueError('Bounded exit requires both device worker and native display')
    if audio50 in ('join','pace','cadence','yield51','recover51','compact54','owner54','trace55','resume55','claim56','retire56') and not media_rejoin:
        raise ValueError(f'audio50 {audio50} requires media rejoin')
    if audio50 and (not dev49 or audio50 not in ('null','bt','adts','raw','lc','join','pace','cadence','yield51','recover51','compact54','owner54','trace55','resume55','claim56','retire56') or
                    not profile or not profile.startswith('#define OASIS_CARSERVICE ') or bt_screen_only):
        raise ValueError('audio50 requires the strict dev49 PC overlay')
    if dev49:
        if dev48 or dev47:
            raise ValueError('Choose one development revision')
        dev48 = True
    if dev48:
        if not (media_burst and usb_guidance and pcm_window):
            raise ValueError('dev48 requires mixed USB and four music slots')
        if dev47:
            raise ValueError('Choose one development revision')
        dev47 = True
    if dev47 and not (a009 and device_build and video_worker and ordered_return and media_rejoin and
                      device_identity and not (worker_exchange or music_head or drain_trial or pcm_span_trial)):
        raise ValueError('dev47 requires the strict integrated worker configuration')
    if pcm_span_trial and (not a009 or not pcm_window or device_identity or music_head or drain_trial):
        raise ValueError('PCM span comparison requires isolated synthetic A009')
    if drain_trial and (not a009 or device_identity or music_head):
        raise ValueError('Run the audio drain comparison alone on synthetic A009')
    if music_head and (not a009 or device_identity):
        raise ValueError('Music head comparison requires A009 with synthetic credentials')
    if a009 and not (prompt_gap and media_burst and playback_four and pcm_window and usb_guidance):
        raise ValueError('A009 requires integrated USB audio and the paired video worker')
    if prompt_gap and not ordered_return:
        raise ValueError('Prompt gap requires ordered return')
    if ordered_return and (return_probe or not bounded_exit or not media_rejoin):
        raise ValueError('Ordered return requires bounded device rejoin without the trace probe')
    if media_rejoin and not (pcm_window and contact_release and (return_probe or ordered_return)):
        raise ValueError('Media rejoin requires private PCM, contact and return trials')
    if contact_release and (not device_build or not video_worker or settings_only):
        raise ValueError('Contact release requires device worker and native display')
    if pcm_window and (not media_burst or not device_build or not video_worker or settings_only):
        raise ValueError('PCM window requires the device USB burst worker')
    if media_burst and not pair_multiblock:
        raise ValueError('media bursts require shared multi-block audio')
    if pair_multiblock and not join_20:
        raise ValueError('Multi-block pairing requires bounded pairing')
    if join_20 and not playback_four:
        raise ValueError('Paired audio requires extended USB output')
    if device_route_status and not (device_build and usb_guidance and video_worker and runtime_acceleration):
        raise ValueError('Session route observations require device USB guidance and a runtime video worker')
    if playback_four and not usb_guidance:
        raise ValueError('Four-slot output requires the USB guidance build')
    if usb_guidance and (not device_build or virtual_lcd_bench or not audio_playback or
                         not bearssl_source or not h264_source or settings_only or guidance_trial):
        raise ValueError('USB guidance requires native device playback, TLS and video')
    if guidance_trial and (device_build or not virtual_lcd_bench or not audio_playback or
                           not bearssl_source or not h264_source or settings_only):
        raise ValueError('Guidance trial requires isolated virtual LCD, TLS, video and playback; never a device build')
    if _stream23 and (device_build or settings_only or video_worker or not runtime_acceleration or
                      not h264_source or not bearssl_source or local_mtls_test or custom_peer_validation or
                      vid1_known_stream or vid1_stock_stream or _phone_header is not None):
        raise ValueError('Stream23 requires a private PC scalar runtime with standard TLS')
    if _phone_header is not None and not vid1_stock_stream:
        raise ValueError('Private replay requires the bounded stock build')
    if vid1_stock_stream:
        if vid1_known_stream or local_mtls_test or custom_peer_validation:
            raise ValueError('Stock fixture requires standard TLS and exclusive fixture selection')
        vid1_known_stream = True
    if ddraw_recheck and (device_build or settings_only or not (runtime_acceleration and directdraw_output and h264_source)):
        raise ValueError('Display recheck requires an isolated runtime DirectDraw build')
    if paired_uyvy and (device_build or not (runtime_acceleration and directdraw_output and h264_source)):
        raise ValueError('Paired UYVY requires an isolated runtime DirectDraw build')
    if bt_screen_only and (device_build or not (audio_playback and audio_capture and field_accel_detail)):
        raise ValueError('BT screen-only comparison requires diagnostic audio and capture outside device builds')
    if worker_exchange and (not video_worker or device_build):
        raise ValueError('Buffer exchange requires the bench video worker')
    if vid1_known_stream and (device_build or not runtime_acceleration or settings_only or not h264_source):
        raise ValueError('VID1 reference stream requires a bench runtime build')
    if device_build and (aa_diagnostics or local_mtls_test or custom_peer_validation or virtual_lcd_bench or
                         field_accel_detail or video_fast_poll or video_batch_read or ui_config_experiment or ui_config_discovery or
                         h264_profile or h264_fast_copy or h264_neon_chroma or neon_bgra or
                         video_format != 'bgra' or video_decoder != 'h264bsd' or codegen != 'armv4t-os'):
        raise ValueError('Device builds must exclude bench-only options')
    if video_worker and (not runtime_acceleration or settings_only or virtual_lcd_bench or
                         video_format != 'bgra'):
        raise ValueError('Video worker requires runtime acceleration and native BGRA')
    if video_batch_read and not field_accel_detail:
        raise ValueError('Batch reads require field acceleration diagnostics')
    if video_fast_poll and not field_accel_detail:
        raise ValueError('Experimental video polling requires field acceleration diagnostics')
    if field_accel_detail and not runtime_acceleration:
        raise ValueError('Field acceleration counters require the selectable native video build')
    if runtime_acceleration and (neon_bgra or h264_neon_chroma):
        raise ValueError('Runtime acceleration cannot use an always-on NEON bench implementation')
    runtime_video = runtime_acceleration and not settings_only
    dsp_video = video_decoder == 'dsp' or runtime_video
    directdraw_output = directdraw_output or runtime_video
    neon_uyvy = neon_uyvy or runtime_video
    neon_bgra_opt_in = neon_bgra_opt_in or runtime_video
    if dsp_video and (virtual_lcd_bench or not h264_source or not bearssl_source):
        raise ValueError('The DSP experiment requires a native-window h264bsd fallback build')
    if neon_uyvy and not directdraw_output:
        raise ValueError('NEON UYVY requires the DirectDraw window path')
    if (neon_bgra or neon_bgra_opt_in or h264_neon_chroma) and (not h264_source or not bearssl_source):
        raise ValueError('The optional NEON build requires native video and BearSSL')
    if directdraw_output and (virtual_lcd_bench or not h264_source or not bearssl_source):
        raise ValueError('DirectDraw output requires a native-window build with h264bsd and BearSSL')
    source = ROOT / 'src/ce'
    exports = rom_exports(rom_evidence) if rom_evidence is not None else rom_exports()
    target_flags, decoder_flags = CODEGEN_FLAGS[codegen]
    options = (*target_flags, '-Wall', '-Wextra', '-Werror', '-ffreestanding', '-fshort-wchar',
               '-fno-stack-protector', '-fno-unwind-tables', '-fno-asynchronous-unwind-tables', '-nostdlib', '-static')
    report, artifacts = {}, {}
    if codegen.startswith('cortex-a8'):
        install = compiler.parent.parent
        libc, = install.glob('arm-none-eabi/lib/arm/v5te/softfp/libc.a')
        libgcc, = install.glob('lib/gcc/arm-none-eabi/*/arm/v5te/softfp/libgcc.a')
        link_libs = (libc, libgcc)
    else:
        link_libs = ('-lc', '-lgcc')
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent.resolve(), prefix='i30-ce-usb-') as directory:
        work = Path(directory)
        environment = dict(os.environ, TEMP=directory, TMP=directory, TMPDIR=directory)

        def run_tool(command):
            subprocess.run(command, check=True, cwd=work, env=environment, timeout=45)

        def compile_neon(source_file, object_file, *flags):
            target = work / object_file
            run_tool([compiler, *options, '-march=armv7-a', '-mtune=cortex-a8', '-mfpu=neon',
                      '-mfloat-abi=softfp', '-fno-lto', '-O3', *flags, '-c', source_file, '-o', target])
            return target

        if _phone_header is not None:
            (work/'oasis_stock_fixture.h').write_text(_phone_header, encoding='ascii')
            digest = 'private-four-au-sha256'
        elif vid1_stock_stream:
            # Compare every submitted byte. Only include the reproducible generated test data.
            from verify_ce_vid1_matrix import fixture
            packets, level = fixture(800, 480, 'baseline', 30, 1500)
            digest = sha256(b''.join(packets)).hexdigest()
            if len(packets) != 4 or level != 31 or digest != (
                    'bec898abb65eb361a708c4eca942863b6c6664d99d827a4585adfa874d1cadcf'):
                raise ValueError('Unexpected x264 reference stream')
            header = ['static const unsigned stock_sizes[] = {' + ','.join(str(len(x)) for x in packets) + '};',
                      'static const uint8_t stock_bytes[] = {']
            for packet in packets:
                for start in range(0, len(packet), 32):
                    header.append(','.join(map(str, packet[start:start+32])) + ',')
            (work/'oasis_stock_fixture.h').write_text(chr(10).join(header + ['};']), encoding='ascii')
        tls_library = build_bearssl(compiler, bearssl_source, work, options, run_tool) if bearssl_source is not None else None
        decoder = None
        if h264_source is not None:
            decoder_source = prepare_h264_fast_copy(h264_source / 'src', work) if h264_fast_copy else h264_source / 'src'
            if a009:
                decoder_source = prepare_h264_poc(decoder_source, work)
            if h264_neon_chroma:
                decoder_source = prepare_h264_neon_chroma(decoder_source, work)
            decoder_flags_extra = ('-finstrument-functions',) if h264_profile else ()
            decoder = build_library(compiler, decoder_source, work, options, 'h264',
                                    (f'-I{decoder_source}', *decoder_flags, *decoder_flags_extra), run_tool)
        settings_api = tuple(name for name in SETTINGS_API if not device_build or name != 'SetSystemTime')
        settings_target = ('i30aa.exe', 'ce_aa_usb_settings.c', settings_api, False)
        targets = (settings_target,) if settings_only else (
            (DRIVER, 'ce_aa_usb_client.c', DRIVER_API, True), settings_target,
            (NAVIGATION_MODULE, 'ce_aa_native_display.cpp', NATIVE_API, True))
        for target, unit, api, is_dll in targets:
            tls = target == DRIVER and tls_library is not None
            if target == 'i30aa.exe':
                api = (*api, 'WriteFile', 'FlushFileBuffers') if runtime_acceleration else (*api, 'FlushFileBuffers')
            if tls:
                api = (*api, *TLS_API)
                if _protected_key:
                    api = (*api, 'CryptUnprotectData')
            video = tls and h264_source is not None
            if video:
                api = (*api, *VIDEO_API)
                if video_worker:
                    api = (*api, 'CreateThread')
                if not virtual_lcd_bench:
                    api = (*api, *FIELD_DIAG_API)
                    if not device_build:
                        api = (*api, *FIELD_DIAG_FILE_API)
                if neon_bgra_opt_in:
                    api = (*api, 'IsProcessorFeaturePresent')
                if dsp_video and not device_build:
                    api = (*api, 'DeviceIoControl', 'SetLastError')
                if night_sensor:
                    api = (*api, 'GetLocalTime')
                if audio_playback:
                    api = (*api, *WAVE_PLAYBACK_API)
                if audio_capture:
                    api = (*api, *WAVE_CAPTURE_API)
                if directdraw_output:
                    api = (*api, 'SendMessageW')
                    if ddraw_recheck:
                        api = (*api, 'PostMessageW')
            if directdraw_output and target == NAVIGATION_MODULE:
                api = (*api, 'LoadLibraryW', 'GetProcAddressW', 'FreeLibrary', 'GetClipBox')
                if neon_uyvy:
                    api = (*api, 'IsProcessorFeaturePresent')
            if dev47 and target == DRIVER:
                api = (*api, 'LoadLibraryW', 'GetProcAddressW', 'FreeLibrary')
            asm = work / 'imports.S'
            asm.write_text(import_assembly(exports, api), encoding='ascii')
            elf = work / (target + '.elf')
            units = [asm]
            if tls and _protected_key:
                units.append('-DOASIS_CE_PROTECTED_KEY')
            if dev47 and target == DRIVER:
                units.extend(('-DOASIS_DEV47', '-DI30_VIDEO_RGB565'))
                if dev48:
                    units.append('-DOASIS_DEV48')
                    if _pc_a010_sw:
                        units.append('-DOASIS_PC_A010_SW')
                        if _pc_split190:
                            units.append('-DOASIS_PC_SPLIT190')
                            if _pc_idle191:
                                units.append('-DOASIS_PC_IDLE191')
                                if _pc_packet196:
                                    units.append('-DOASIS_PC_PACKET196')
                                    if _pc_reserve205:
                                        units.append('-DOASIS_PC_RESERVE205')
                                        if _pc_cadence206:
                                            units.append('-DOASIS_PC_CADENCE206')
                if dev49:
                    units.append('-DOASIS_DEV49')
                    if audio50:
                        units.append('-DOASIS_AUDIO50=' + str(dict(bt=0,null=1,raw=2,adts=4,lc=4,join=4,pace=4,cadence=4,yield51=4,recover51=4,compact54=4,owner54=4,trace55=4,resume55=4,claim56=4,retire56=4)[audio50]))
                        if audio50 in ('lc','join','pace','cadence','yield51','recover51','compact54','owner54','trace55','resume55','claim56','retire56'):
                            units.append('-DOASIS_LC50')
                        if audio50 in ('join','pace','cadence','yield51','recover51','compact54','owner54','trace55','resume55','claim56','retire56'):
                            units.append('-DOASIS_LC_REJOIN50')
                        if audio50 in ('pace','cadence','yield51','recover51','compact54','owner54','trace55','resume55','claim56','retire56'):
                            units.append('-DOASIS_PACE51')
                        if audio50 in ('cadence','yield51','recover51','compact54','owner54','trace55','resume55','claim56','retire56'):
                            units.append('-DOASIS_CADENCE51')
                        if audio50=='yield51':
                            units.append('-DOASIS_YIELD51')
                        if audio50 in ('compact54','owner54','trace55','resume55','claim56','retire56'):
                            units.append('-DOASIS_COMPACT54')
                        if audio50=='retire56':
                            units.append('-DOASIS_RETIRE56')
                            if focus57:
                                units.append('-DOASIS_FOCUS57')
                        if audio50 in ('claim56','retire56'):
                            units.append('-DOASIS_CLAIM56')
                        if audio50 in ('trace55','resume55','claim56','retire56'):
                            units.append('-DOASIS_EXIT55')
                        if audio50 in ('owner54','trace55','resume55','claim56','retire56'):
                            units.append('-DOASIS_OWNER54')
                        if audio50 in ('recover51','compact54','owner54','trace55','resume55','claim56','retire56'):
                            units.append('-DOASIS_RECOVER51')
            if bt_screen_only:
                units.append('-DI30_BT_SCREEN_ONLY')
            if worker_exchange:
                units.append('-DI30_WORKER_EXCHANGE')
            if _stream23:
                units.append('-DI30_VID1_STREAM23')
            if vid1_known_stream:
                units.append('-DI30_VID1_KNOWN_STREAM')
                if vid1_stock_stream:
                    units.extend(('-DI30_VID1_STOCK_STREAM', f'-I{work}'))
                    if _phone_header is not None:
                        units.append('-DI30_VID1_PHONE_REPLAY')
            if bounded_exit:
                units.append('-DOASIS_GRACE19=1')
            if ordered_return and target == DRIVER:
                units.append('-DI30_RETURN15_TRIAL=1')
                if prompt_gap:
                    units.append('-DOASIS_PROMPT_GAP=1')
                if a009:
                    units.append('-DOASIS_A009=1')
                    if music_head:
                        units.append('-DOASIS_MUSIC_HEAD=1')
                    if drain_trial:
                        units.append('-DOASIS_DRAIN_TRIAL=1')
                    if pcm_span_trial:
                        units.append('-DOASIS_PCM_SPAN_TRIAL=1')
            if return_probe and target == 'i30usb.dll':
                units.extend(('-DI30_RETURN15_TRIAL=1','-DI30_TRACE16=1'))
            if device_build:
                units.append('-DI30_DEVICE_BUILD')
            if runtime_acceleration and target != NAVIGATION_MODULE:
                units.append('-DI30_RUNTIME_ACCELERATION')
            if target == DRIVER:
                units.extend((f'-DI30_AOA_MANUFACTURER="{aoa_manufacturer}"',
                              f'-DI30_AOA_MODEL="{aoa_model}"', f'-DI30_AOA_VERSION="{aoa_version}"',
                              source / unit, source / 'aa_wire.c'))
            else:
                units.append(source / 'ce_aa_usb_session.c')
                if target == NAVIGATION_MODULE:
                    native = work / 'navigation.o'
                    native_flags = ['-DOASIS_GRACE19=1'] if bounded_exit else []
                    if audio50 in ('trace55','resume55','claim56','retire56'):
                        native_flags.append('-DOASIS_EXIT55')
                    if audio50 in ('claim56','retire56'):
                        native_flags.append('-DOASIS_CLAIM56')
                    if audio50 in ('resume55','claim56','retire56'):
                        native_flags.append('-DOASIS_RECHECK55')
                    if audio50 in ('owner54','trace55','resume55','claim56','retire56'):
                        native_flags.append('-DOASIS_OWNER54')
                    if _pc_map_handoff:
                        # Match the installed map's same-owner protocol, including
                        # the last-moment worker check and manual disconnect guard.
                        native_flags.extend(('-DOASIS_ROUTE62', '-DOASIS_TRANSITION83', '-DOASIS_PRESENT109'))
                    if contact_release:
                        native_flags.append('-DOASIS_CONTACT_RELEASE')
                    if directdraw_output:
                        native_flags.append('-DI30_CE_DDRAW_OUTPUT')
                        if ddraw_recheck:
                            native_flags.append('-DI30_DDRAW_RECHECK_TRIAL')
                    if dsp_video:
                        native_flags.append('-DI30_CE_DSP_VIDEO')
                    if neon_uyvy:
                        native_flags.append('-DI30_CE_NEON_UYVY')
                        flags = ['-DI30_PAIR_UYVY_TRIAL'] if paired_uyvy else []
                        units.append(compile_neon(source / 'ce_aa_uyvy_neon.c', 'uyvy-neon.o', *flags))
                    run_tool([compiler, *options, *native_flags, '-fno-exceptions', '-fno-rtti',
                              '-c', source / unit, '-o', native])
                    units.extend((native, *(link_libs if dsp_video or neon_uyvy else link_libs[:1])))
                else:
                    units.append(source / unit)
            if tls:
                if profile and target == DRIVER:
                    (work/'oasis_identity.h').write_text(profile, encoding='ascii')
                    units.extend(('-DOASIS_ENROLLED=1', f'-I{work}'))
                units.extend(('-DI30_NATIVE_TLS', f'-I{bearssl_source / "inc"}', source / 'ce_aa_tls.c'))
                if aa_diagnostics:
                    units.append('-DI30_AA_DIAGNOSTICS=1')
                if local_mtls_test:
                    units.extend(('-DUSE_EXTERNAL_TLS_CREDS=1', '-DI30_LOCAL_MTLS_TEST=1'))
                if custom_peer_validation:
                    policy = {'registered-key': 1, 'ca-chain': 2, 'extract-only': 3,
                              'accept-any': 4}[custom_peer_validation]
                    key_type = {'all': 0, 'rsa': 1, 'ecc': 2}[custom_key_type]
                    units.extend(('-DI30_CUSTOM_PEER_VALIDATION=1', f'-DI30_CUSTOM_PEER_POLICY={policy}U',
                                  f'-DI30_CUSTOM_KEY_TYPE={key_type}U'))
                if video:
                    units.extend(('-DI30_NATIVE_VIDEO', f'-I{h264_source / "src"}', source / 'ce_aa_video.c',
                                  source / 'ce_aa_projection.c', decoder))
                    if not virtual_lcd_bench:
                        units.extend(('-DI30_FIELD_DIAGNOSTICS', source / 'ce_aa_field_diag.c'))
                    if video_worker:
                        units.append('-DI30_VIDEO_WORKER')
                    if field_accel_detail:
                        units.append('-DI30_FIELD_ACCEL_DETAIL')
                        if video_fast_poll:
                            units.append('-DI30_VIDEO_FAST_POLL')
                        if video_batch_read:
                            units.append('-DI30_VIDEO_BATCH_READ')
                    if directdraw_output:
                        units.extend(('-DI30_CE_DDRAW_OUTPUT', '-DI30_VIDEO_UYVY_STAGING'))
                        if ddraw_recheck:
                            units.append('-DI30_DDRAW_RECHECK_TRIAL')
                    if dsp_video:
                        adapter = 'ce_dsp_blocked.c' if device_build else 'experiments/ce_dsp_video.c'
                        units.extend(('-DI30_CE_DSP_VIDEO', source / adapter))
                    if neon_bgra or neon_bgra_opt_in:
                        units.extend(('-DI30_VIDEO_NEON_BGRA',
                                      compile_neon(source / 'ce_aa_bgra_neon.c', 'bgra-neon.o')))
                    if neon_bgra_opt_in:
                        units.append('-DI30_VIDEO_NEON_BGRA_OPT_IN')
                    if h264_neon_chroma:
                        units.append(compile_neon(source / 'experiments/h264_chroma_neon.c', 'chroma-neon.o'))
                    if night_sensor:
                        units.append('-DI30_PROJECTION_NIGHT_SENSOR=1')
                    if audio_playback:
                        units.extend(('-DI30_CE_WAVE_NATIVE=1', source / 'ce_wave.c'))
                    if guidance_trial:
                        units.append('-DI30_GUIDANCE_TRIAL=1')
                    if usb_guidance:
                        units.append('-DI30_USB_GUIDANCE=1')
                        if device_route_status:
                            units.append('-DI30_DEVICE_ROUTE_STATUS=1')
                        if playback_four:
                            units.append('-DOASIS_PLAYBACK_FOUR=1')
                        if join_20:
                            units.append('-DOASIS_JOIN_20=1')
                            if pair_multiblock:
                                units.append('-DOASIS_PAIR_MULTIBLOCK=1')
                                if media_burst:
                                    units.append('-DOASIS_MEDIA_BURST=1')
                                    if pcm_window:
                                        units.append('-DOASIS_PCM_WINDOW=1')
                                    if media_rejoin:
                                        units.append('-DOASIS_MEDIA_REJOIN=1')
                    if audio_capture:
                        units.append('-DI30_CE_WAVE_CAPTURE=1')
                    if h264_profile:
                        units.append(source / 'ce_aa_profile.c')
                    if video_format == 'rgb565':
                        units.append('-DI30_VIDEO_RGB565')
                    if virtual_lcd_bench:
                        units.append('-DI30_VIRTUAL_LCD_BENCH')
                    if ui_config_experiment or ui_config_discovery:
                        units.append(source / 'ce_aa_uiconfig.c')
                        units.extend(inset_defines('MARGINS', ui_config_margins))
                        units.extend(inset_defines('CONTENT', ui_config_content))
                        units.extend(inset_defines('STABLE', ui_config_stable))
                    if ui_config_experiment:
                        units.append('-DI30_UI_CONFIG_EXPERIMENT')
                    if ui_config_discovery:
                        units.append('-DI30_UI_CONFIG_DISCOVERY')
                units.extend((tls_library, *link_libs))
            elif target == DRIVER:
                # The standalone version probe uses memcpy and memset as well.
                units.extend(link_libs)
            linker = f'-Wl,--emit-relocs,-T,{source / "ce_minimal.ld"}'
            keep_usb_entry = ('-Wl,--gc-sections,-u,USBDeviceAttach',) if video else ()
            link_dirs = ()
            if codegen.startswith('cortex-a8'):
                install = compiler.parent.parent
                candidates = (*install.glob('lib/gcc/arm-none-eabi/*/arm/v5te'),
                              install / 'arm-none-eabi/lib/arm/v5te')
                link_dirs = tuple(f'-L{path}' for path in candidates if path.is_dir())
            run_tool([compiler, *options, *link_dirs, linker, *keep_usb_entry, '-o', elf, *units])
            sections, entry, directory_rva, iat = native_sections(elf)
            if is_dll:
                names = ('USBDeviceAttach',) if target == DRIVER else (
                    'I30AutoStartProjection', 'I30RouteProjectionTouch', 'I30StockDisplayChanged', 'I30ToggleProjection')
                sections = dll_sections(elf, sections, target, names)
            image = pe_image(sections, entry, directory_rva, iat, api=api, dll=is_dll)
            exe = work / target
            exe.write_bytes(image)
            report[target] = inspect(exe, exports)
            report[target]['codegen'] = codegen
            if device_build:
                report[target]['device_build'] = True
                report[target]['bounded_exit'] = bounded_exit
                if profile and target == DRIVER:
                    report[target]['identity_binding'] = sha256(profile.encode('ascii')).hexdigest()
                    if profile.startswith('#define OASIS_CARSERVICE '):
                        report[target]['peer_service'] = 'CarService'
                if target == DRIVER and media_rejoin:
                    report[target]['media_rejoin'] = True
                    report[target]['ordered_return'] = ordered_return
                    if prompt_gap:
                        report[target]['prompt_gap_ms'] = 400
                    if a009:
                        report[target]['prompt_start_slots'] = 2
                        report[target]['poc_single_guard'] = True
                        if music_head:
                            report[target]['lab_music_head_ms'] = 20
                        if drain_trial:
                            report[target]['lab_drain_ms'] = 2000
                if return_probe:
                    report[target]['lab_return_probe'] = True
            if local_mtls_test:
                report[target]['local_mtls_test'] = True
            if target == DRIVER:
                report[target]['aa_diagnostics'] = bool(aa_diagnostics)
                if guidance_trial:
                    report[target]['guidance_trial_virtual_only'] = True
                if usb_guidance:
                    if device_route_status:
                        report[target]['device_route_status'] = 'session choice and AA WaveOut lease only'
                    report[target]['prompt_pair_ms'] = 60 if join_20 else 0
                    if media_burst:
                        report[target]['media_packet_slots'] = 4
                        if pcm_window:
                            report[target]['pcm_read_limit'] = 7680 if pcm_span_trial else 4096
                    if pair_multiblock:
                        report[target]['prompt_packet_ms'] = [20, 40, 80]
                    report[target]['playback_slots'] = 4 if playback_four else 3
                    report[target]['usb_guidance'] = 'USB selection only, PCM16 mono 16 kHz, 25% media gain'
            if _pc_map_handoff and target == NAVIGATION_MODULE:
                report[target]['pc_map_handoff'] = ['route62', 'transition83', 'present109']
            if contact_release and target == NAVIGATION_MODULE:
                report[target]['wait_up_on_reset'] = True
            if directdraw_output and target in (DRIVER, NAVIGATION_MODULE):
                report[target]['directdraw_output'] = True
                if ddraw_recheck:
                    report[target]['ddraw_recheck'] = True
            if neon_uyvy and target == NAVIGATION_MODULE:
                report[target]['neon_uyvy'] = True
                if paired_uyvy:
                    report[target]['paired_uyvy'] = True
                with elf.open('rb') as linked:
                    symbols = ELFFile(linked).get_section_by_name('.symtab')
                    pack = symbols.get_symbol_by_name('i30_neon_pack_uyvy')
                    packed = [s for s in symbols.iter_symbols()
                              if 'copy_packed_uyvy' in s.name and s['st_info']['type'] == 'STT_FUNC']
                    if len(packed) == 1:
                        report[target]['packed_uyvy_rva'] = packed[0]['st_value'] - IMAGE_BASE
                    report[target]['neon_uyvy_rva'] = pack[0]['st_value'] - IMAGE_BASE
            if custom_peer_validation:
                report[target]['custom_peer_validation'] = custom_peer_validation
                report[target]['custom_key_type'] = custom_key_type
            if target == DRIVER:
                report[target]['aoa_manufacturer'] = aoa_manufacturer
                report[target]['aoa_model'] = aoa_model
                report[target]['aoa_version'] = aoa_version
            if video:
                if device_build:
                    if any(row['name'] in FIELD_DIAG_FILE_API for row in report[target]['imports']):
                        raise ValueError('Device video image must not import field log file writes')
                    report[target]['field_metrics_sink'] = 'opt-in-debug-output'
                if dsp_video:
                    if device_build:
                        # Check the actual linked import list and PC-only strings as well.
                        imports = {row['name'] for row in report[target]['imports']}
                        if (imports.intersection({'DeviceIoControl', 'SetLastError'}) or
                                any(word.encode('utf-16le') in image for word in
                                    ('VID1:', 'VID23.PC', 'VID23 ACK', 'i30.GD13MY.VID1.Experimental'))):
                            raise ValueError('device image contains experimental VID1 access')
                        report[target]['video_decoder'] = 'i30sf9-or-h264bsd' if dev47 else 'h264bsd'
                        report[target]['vid1_policy'] = 'blocked-no-physical-fence'
                    else:
                        report[target]['video_decoder'] = 'experimental-vid1-with-h264bsd-fallback'
                report[target]['video_format'] = 'rgb565' if dev47 else video_format
                if dev48:
                    if dev49:
                        if audio50:
                            report[target]['pc_audio50'] = 'focus57' if focus57 else audio50
                        report[target]['dev49'] = 'PC only, preemption-aware mixed audio'
                    report[target]['dev48'] = 'authenticated PCM slots and padded video exchange, scalar GDI only'
                    if _pc_a010_sw:
                        report[target]['pc_a010_sw'] = 'PC only, A010 software decoder bindings'
                        if _pc_split190:
                            report[target]['pc_split190'] = 'PC only, stock music and USB guidance'
                            if _pc_idle191:
                                report[target]['pc_idle191'] = 'PC only, release returned guide headers'
                                if _pc_packet196:
                                    report[target]['pc_packet196'] = 'PC only, exact prompt lengths'
                                    if _pc_reserve205:
                                        report[target]['pc_guide_slots205'] = 16
                                        if _pc_cadence206:
                                            report[target]['pc_cadence206'] = True
                    else:
                        report[target]['video_decoder'] = 'i30sf48-or-h264bsd'
                elif dev47:
                    report[target]['dev47'] = 'external scalar with h264bsd fallback, software GDI'
                report[target]['night_sensor'] = bool(night_sensor)
                report[target]['audio_playback'] = bool(audio_playback)
                report[target]['audio_capture'] = bool(audio_capture)
                if video_worker:
                    report[target]['video_worker'] = 'one-slot-software-gdi'
                if bt_screen_only:
                    report[target]['bt_screen_only'] = True
                if worker_exchange:
                    report[target]['worker_exchange'] = True
                if _stream23:
                    report[target]['vid1_stream23'] = True
                if vid1_known_stream:
                    report[target]['vid1_known_stream'] = True
                    if vid1_stock_stream:
                        report[target]['vid1_stock_stream'] = digest
                if field_accel_detail:
                    report[target]['field_accel_detail'] = True
                    if video_fast_poll:
                        report[target]['video_fast_poll'] = True
                    if video_batch_read:
                        report[target]['video_batch_read'] = True
                report[target]['h264_fast_copy'] = h264_fast_copy
                report[target]['ui_config_experiment'] = bool(ui_config_experiment)
                report[target]['ui_config_discovery'] = bool(ui_config_discovery)
                if neon_bgra:
                    report[target]['neon_bgra_bench'] = True
                if neon_bgra_opt_in:
                    report[target]['neon_bgra_opt_in'] = True
                if h264_neon_chroma:
                    report[target]['h264_neon_chroma_bench'] = True
                sample_symbols = {'h264bsdDecode', 'h264bsdNextOutputPictureBGRA', 'i30_yuv420_bgra_neon',
                                  'h264bsdConvertToBGRA', 'i30_bgra_blocks', 'i30_yuv420_to_rgb565', 'i30_video_push',
                                  '__cyg_profile_func_enter', '__cyg_profile_func_exit'}
                with elf.open('rb') as linked:
                    symbols = ELFFile(linked).get_section_by_name('.symtab')
                    entries = list(symbols.iter_symbols())
                    report[target]['video_profile_rvas'] = {
                        symbol.name: symbol['st_value'] - IMAGE_BASE for symbol in entries
                        if symbol.name in sample_symbols
                    }
                    report[target]['video_function_rvas'] = {
                        symbol.name: symbol['st_value'] - IMAGE_BASE for symbol in entries
                        if symbol.name and symbol['st_shndx'] != 'SHN_UNDEF'
                        and symbol.entry['st_info']['type'] == 'STT_FUNC'
                    }
                    report[target]['profile_hook_rvas'] = {
                        symbol.name: symbol['st_value'] - IMAGE_BASE for symbol in entries
                        if symbol.name in ('__cyg_profile_func_enter', '__cyg_profile_func_exit')
                    }
            if [entry['name'] for entry in report[target]['imports']] != list(api):
                raise ValueError('Unexpected CE imports')
            if is_dll:
                program = pefile.PE(data=bytes(image))
                if not program.is_dll() or not program.DIRECTORY_ENTRY_BASERELOC or [
                        symbol.name.decode('ascii') for symbol in program.DIRECTORY_ENTRY_EXPORT.symbols] != list(names):
                    raise ValueError(f'Invalid CE DLL exports for {target}')
                report[target]['exports'] = {symbol.name.decode('ascii'): hex(symbol.address)
                                             for symbol in program.DIRECTORY_ENTRY_EXPORT.symbols}
                if target == DRIVER:
                    report[target]['export'] = report[target]['exports']['USBDeviceAttach']
            report[target]['sha256'] = sha256(image).hexdigest()
            if tls and _protected_key:
                report[target]['private_key_storage'] = 'ce-dpapi-der-v1'
            artifacts[target] = image
    output.mkdir(parents=True, exist_ok=False)
    for target, data in artifacts.items():
        (output / target).write_bytes(data)
    if bearssl_source is not None:
        (output / 'BearSSL-LICENSE.txt').write_bytes((bearssl_source / 'LICENSE.txt').read_bytes())
    if h264_source is not None:
        (output / 'h264bsd-LICENSE.md').write_bytes((h264_source / 'LICENSE.md').read_bytes())
    (output / 'abi.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return report


def main(*, _phone_header=None, _stream23=False):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--rom-exports', type=Path, help='Use a local GD13MY CE ROM export inventory')
    parser.add_argument('--device-build', action='store_true', help='Omit the PC clock helper and reject test flags')
    parser.add_argument('--settings-only', action='store_true', help='Build only the WinCE settings executable')
    parser.add_argument('--bearssl-source', type=Path, help='Include the native TLS stage from an extracted BearSSL release')
    parser.add_argument('--h264-source', type=Path, help='Include the guest video channel and decoder for an authorized surface')
    parser.add_argument('--virtual-lcd-bench', action='store_true', help='Use the LCD in an isolated virtual-phone test image')
    parser.add_argument('--directdraw-output', action='store_true',
                        help='Opt in to CE SDK DirectDraw through the native projection window')
    parser.add_argument('--video-decoder', choices=('h264bsd', 'dsp'), default='h264bsd',
                        help='Select h264bsd or opt into the experimental GD13MY VID1 decoder')
    parser.add_argument('--neon-uyvy', action='store_true',
                        help='Use NEON for I420-to-UYVY in the optional DirectDraw provider')
    parser.add_argument('--neon-bgra', action='store_true',
                        help='Use the Cortex-A8 NEON BGRA converter in an opt-in projection build')
    parser.add_argument('--neon-bgra-opt-in', action='store_true',
                        help='Enable NEON BGRA only with the DiskA3 marker and an OS feature check')
    parser.add_argument('--video-format', choices=('bgra', 'rgb565'), default='bgra',
                        help='Select the WinCE DIB color path; BGRA remains the validated fallback')
    parser.add_argument('--codegen', choices=tuple(CODEGEN_FLAGS), default='armv4t-os',
                        help='Compiler/architecture preset; non-baseline presets are experimental')
    parser.add_argument('--h264-profile', action='store_true',
                        help='Instrument h264bsd with -finstrument-functions for ARM fixture profiling')
    parser.add_argument('--h264-fast-copy', action='store_true',
                        help='Opt-in inline aligned memcpy specialization for h264bsd reference rows')
    parser.add_argument('--h264-neon-chroma', action='store_true',
                        help='Use experimental 8-wide NEON chroma interpolation in an opt-in projection build')
    parser.add_argument('--aoa-model', choices=('Android Auto', 'Android Open Automotive Protocol'),
                        default='Android Auto',
                        help='AOA model string; AARE v1.6.0 accepts both values; default preserves the stable identity')
    parser.add_argument('--aoa-version', choices=('1.0', '2.0'), default='1.0',
                        help='AOA version string; AARE v1.6.0 ignores it; 2.0 changes the Android default-app key')
    parser.add_argument('--aoa-manufacturer', default='i30 Research',
                        help='AOA manufacturer string; AARE v1.6.0 ignores it; changes the Android accessory identity')
    parser.add_argument('--ui-config-experiment', action='store_true',
                        help='Opt-in video-channel 0x8009 request and 0x800A reply handling')
    parser.add_argument('--ui-config-discovery', action='store_true',
                        help='Opt-in VideoConfiguration.ui_config in service discovery')
    parser.add_argument('--ui-config-margins', help='Margins TOP,BOTTOM,LEFT,RIGHT for the experiment')
    parser.add_argument('--ui-config-content', help='Content insets TOP,BOTTOM,LEFT,RIGHT for the experiment')
    parser.add_argument('--ui-config-stable', help='Stable insets TOP,BOTTOM,LEFT,RIGHT for the experiment')
    parser.add_argument('--local-mtls-test', action='store_true',
                        help='Opt-in isolated local mTLS profile; requires src/ce/tls_creds.h and appends a suffix to the output path')
    parser.add_argument('--custom-peer-validation',
                        choices=('registered-key', 'ca-chain', 'extract-only', 'accept-any'),
                        help='Opt-in custom peer-validation policy; requires --local-mtls-test and appends a separate output suffix')
    parser.add_argument('--custom-key-type', choices=('all', 'rsa', 'ecc'), default='all',
                        help='Restrict the registered-key table for type-mismatch tests')
    parser.add_argument('--aa-diagnostics', action='store_true',
                        help='Enable bounded Android Auto transport/TLS/AAP diagnostics in the CE USB DLL')
    parser.add_argument('--night-sensor', action='store_true',
                        help='Advertise the head unit’s clock-based day/night display mode as an AAP sensor')
    parser.add_argument('--audio-playback', action='store_true',
                        help='Advertise and handle a WinCE PCM media sink when its WaveOut format is available')
    parser.add_argument('--pcm-span-trial', action='store_true', help='PC only, group 15 full PCM packets')
    parser.add_argument('--drain-trial', action='store_true', help='PC only, defer unsolicited regrant during retired music')
    parser.add_argument('--music-head', action='store_true', help='PC only, leave the first prompt queued for one music block')
    parser.add_argument('--audio50', choices=('null','bt','adts','raw','lc','join','pace','cadence','yield51','recover51','compact54','owner54','trace55','resume55','claim56','retire56','focus57'), help='PC-only dev49 audio experiment')
    parser.add_argument('--dev49', action='store_true', help='Separate PC candidate with stock audio handoff')
    parser.add_argument('--dev48', action='store_true', help='Separate scalar and PCM PC candidate')
    parser.add_argument('--dev47', action='store_true', help='Separate scalar PC experiment only')
    parser.add_argument('--a009', action='store_true', help='Bounded mixed onset, direct resampling and POC guard')
    parser.add_argument('--prompt-gap', action='store_true', help='Bounded silence after mixed underruns')
    parser.add_argument('--ordered-return', action='store_true', help='Bounded STOP/START recovery without trace logging')
    parser.add_argument('--return-probe', action='store_true', help='Isolated STOP/START experiment only, not an OEM candidate')
    parser.add_argument('--device-identity', type=Path, help='Public client and ca hashes plus peer hash or CarService and ca_der hex')
    parser.add_argument('--bounded-exit', action='store_true', help='Yield display then negotiate authenticated local shutdown')
    parser.add_argument('--media-rejoin', action='store_true', help='Private ordered audio regrant experiment')
    parser.add_argument('--contact-release', action='store_true', help='Wait for UP after cancelling a held AA contact')
    parser.add_argument('--pcm-window', action='store_true', help='Bounded USB reads for encrypted audio bodies')
    parser.add_argument('--media-burst', action='store_true', help='Buffer up to four back-to-back USB music packets')
    parser.add_argument('--pair-multiblock', action='store_true', help='Pair fresh 40/80 ms music after idle gaps')
    parser.add_argument('--join-20', action='store_true', help='Bound the short USB music and prompt pairing interval')
    parser.add_argument('--playback-four', action='store_true', help='Opt-in fourth 20 ms output slot for USB guidance')
    parser.add_argument('--device-route-status', action='store_true', help='Publish read-only AA session route and output lease for enhanced settings')
    parser.add_argument('--usb-guidance', action='store_true', help='Device USB music and guidance mixer')
    parser.add_argument('--guidance-trial', action='store_true',
                        help='Isolated virtual-only guidance channel experiment; forbidden for device builds')
    parser.add_argument('--audio-capture', action='store_true',
                        help='Advertise a WaveIn microphone that opens on a projected voice request')
    parser.add_argument('--runtime-acceleration', action='store_true',
                        help='Build the stock settings selector and all optional video paths with software as the safe default')
    parser.add_argument('--video-batch-read', action='store_true',
                        help='Diagnostic only, aggregate known video-phase USB reads up to 4096 bytes')
    parser.add_argument('--vid1-stock-stream', action='store_true',
                        help='PC only: admit exactly the four generated AUs and stock DSP output under X')
    parser.add_argument('--vid1-known-stream', action='store_true',
                        help='Bench only: reject X output differing from the four-frame reference')
    parser.add_argument('--ddraw-recheck', action='store_true', help='Bench only: queue an ownership recheck before USB focus send')
    parser.add_argument('--paired-uyvy', action='store_true', help='Bench only: reuse chroma over two output lines')
    parser.add_argument('--bt-screen-only', action='store_true',
                        help='Bench only: omit USB audio and microphone services in stock Bluetooth mode')
    parser.add_argument('--worker-exchange', action='store_true',
                        help='Bench only: exchange the complete video message with the idle decoder slot')
    parser.add_argument('--video-worker', action='store_true',
                        help='Run software GDI in a single-slot worker, acknowledge on the TLS thread')
    parser.add_argument('--video-fast-poll', action='store_true',
                        help='Diagnostic only: retry pending projection USB IN after 1 ms once')
    parser.add_argument('--field-accel-detail', action='store_true',
                        help='Build a separate diagnostic image with bounded acceleration counters')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.video_decoder == 'dsp' and (args.virtual_lcd_bench or not args.h264_source):
        parser.error('--video-decoder dsp requires --h264-source and a native window')
    if args.neon_uyvy and not args.directdraw_output:
        parser.error('--neon-uyvy requires --directdraw-output')
    if args.custom_peer_validation and not args.local_mtls_test:
        parser.error('--custom-peer-validation requires --local-mtls-test')
    if args.local_mtls_test:
        if not args.bearssl_source:
            parser.error('--local-mtls-test requires --bearssl-source')
        if not (ROOT / 'src/ce/tls_creds.h').is_file():
            parser.error('--local-mtls-test requires src/ce/tls_creds.h; copy src/ce/tls_creds.example.h and supply local Phase 3 credentials')
    if args.h264_source and (not args.bearssl_source or not (args.h264_source / 'src/h264bsd_decoder.h').is_file() or
                             not (args.h264_source / 'LICENSE.md').is_file()):
        parser.error('--h264-source needs an h264bsd source tree and --bearssl-source')
    if args.virtual_lcd_bench and not args.h264_source:
        parser.error('--virtual-lcd-bench requires --h264-source')
    if args.neon_bgra and args.neon_bgra_opt_in:
        parser.error('Choose forced NEON BGRA for a bench or runtime opt-in')
    if (args.neon_bgra or args.neon_bgra_opt_in or args.h264_neon_chroma) and not args.h264_source:
        parser.error('NEON requires --h264-source')
    if args.aa_diagnostics and (not args.h264_source or not args.bearssl_source):
        parser.error('--aa-diagnostics requires both --bearssl-source and --h264-source')
    if args.night_sensor and not args.h264_source:
        parser.error('--night-sensor requires --h264-source')
    if args.audio_playback and not args.h264_source:
        parser.error('--audio-playback requires --h264-source')
    if args.audio_capture and not args.audio_playback:
        parser.error('--audio-capture requires --audio-playback')
    if args.runtime_acceleration and ((not args.h264_source and not args.settings_only) or args.virtual_lcd_bench or
                                      args.neon_bgra or args.h264_neon_chroma):
        parser.error('--runtime-acceleration requires native h264bsd and runtime-gated NEON')
    if args.video_fast_poll and not args.field_accel_detail:
        parser.error('--video-fast-poll requires --field-accel-detail')
    if args.field_accel_detail and not args.runtime_acceleration:
        parser.error('--field-accel-detail requires --runtime-acceleration')
    try:
        manufacturer_bytes = args.aoa_manufacturer.encode('ascii')
    except UnicodeEncodeError:
        parser.error('--aoa-manufacturer must be ASCII')
    if len(manufacturer_bytes) > 35:
        parser.error('--aoa-manufacturer must fit the 36-byte AOA string buffer')
    output = args.output
    if args.video_decoder == 'dsp':
        output = output.with_name(f'{output.name}-dsp-experiment')
    if args.guidance_trial:
        output = output.with_name(f'{output.name}-guidance-trial')
    if args.neon_uyvy:
        output = output.with_name(f'{output.name}-neon-uyvy')
    if args.neon_bgra:
        output = output.with_name(f'{output.name}-neon-bgra-bench')
    if args.h264_neon_chroma:
        output = output.with_name(f'{output.name}-neon-chroma-bench')
    if args.local_mtls_test:
        output = output.with_name(f'{output.name}-local-mtls-test')
    if args.custom_peer_validation:
        suffix = f'{output.name}-custom-{args.custom_peer_validation}'
        if args.custom_peer_validation == 'registered-key':
            suffix = f'{suffix}-{args.custom_key_type}'
        output = output.with_name(suffix)
    if args.field_accel_detail:
        output = output.with_name(f'{output.name}-field-diagnostic')
    if args.video_fast_poll:
        output = output.with_name(f'{output.name}-fast-poll')
    if args.ddraw_recheck:
        output = output.with_name(f'{output.name}-recheck')
    if args.paired_uyvy:
        output = output.with_name(f'{output.name}-paired')
    if args.bt_screen_only:
        output = output.with_name(f'{output.name}-bt')
    if args.worker_exchange:
        output = output.with_name(f'{output.name}-exchange')
    if args.vid1_stock_stream:
        output = output.with_name(f'{output.name}-vid1-stock')
    if args.vid1_known_stream:
        output = output.with_name(f'{output.name}-vid1-fixture')
    if args.audio50:
        output = output.with_name(f'{output.name}-audio50-{args.audio50}')
    if args.video_worker:
        if args.dev49:
            output = output.with_name(f'{output.name}-dev49')
        elif args.dev48:
            output = output.with_name(f'{output.name}-dev48')
        elif args.dev47:
            output = output.with_name(f'{output.name}-dev47')
        output = output.with_name(f'{output.name}-worker')
    if args.video_batch_read:
        output = output.with_name(f'{output.name}-batch')
    report = build(args.compiler.resolve(strict=True), output,
                   args.bearssl_source.resolve(strict=True) if args.bearssl_source else None,
                   args.h264_source.resolve(strict=True) if args.h264_source else None, args.virtual_lcd_bench,
                   args.video_format, args.codegen, args.h264_profile, args.h264_fast_copy,
                   aoa_model=args.aoa_model, aoa_version=args.aoa_version,
                   aoa_manufacturer=args.aoa_manufacturer,
                   ui_config_experiment=args.ui_config_experiment,
                   ui_config_discovery=args.ui_config_discovery,
                   ui_config_margins=args.ui_config_margins,
                   ui_config_content=args.ui_config_content,
                   ui_config_stable=args.ui_config_stable,
                   local_mtls_test=args.local_mtls_test,
                   custom_peer_validation=args.custom_peer_validation,
                   custom_key_type=args.custom_key_type, aa_diagnostics=args.aa_diagnostics,
                   night_sensor=args.night_sensor, audio_playback=args.audio_playback,
                   audio_capture=args.audio_capture, neon_bgra=args.neon_bgra,
                   h264_neon_chroma=args.h264_neon_chroma, directdraw_output=args.directdraw_output,
                   video_decoder=args.video_decoder, neon_uyvy=args.neon_uyvy,
                   neon_bgra_opt_in=args.neon_bgra_opt_in, runtime_acceleration=args.runtime_acceleration,
                   settings_only=args.settings_only, rom_evidence=args.rom_exports,
                   field_accel_detail=args.field_accel_detail, video_fast_poll=args.video_fast_poll,
                   video_batch_read=args.video_batch_read, device_build=args.device_build, video_worker=args.video_worker,
                   vid1_known_stream=args.vid1_known_stream, vid1_stock_stream=args.vid1_stock_stream,
                   _phone_header=_phone_header, _stream23=_stream23,
                   worker_exchange=args.worker_exchange,
                   bt_screen_only=args.bt_screen_only, paired_uyvy=args.paired_uyvy, ddraw_recheck=args.ddraw_recheck,
                   guidance_trial=args.guidance_trial, usb_guidance=args.usb_guidance, device_route_status=args.device_route_status, playback_four=args.playback_four, join_20=args.join_20, pair_multiblock=args.pair_multiblock, media_burst=args.media_burst, bounded_exit=args.bounded_exit, return_probe=args.return_probe, device_identity=args.device_identity, pcm_window=args.pcm_window, contact_release=args.contact_release, media_rejoin=args.media_rejoin, ordered_return=args.ordered_return, prompt_gap=args.prompt_gap, a009=args.a009, dev47=args.dev47, dev48=args.dev48, dev49=args.dev49, audio50=args.audio50, music_head=args.music_head, drain_trial=args.drain_trial, pcm_span_trial=args.pcm_span_trial)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
