"""Build standalone .061 diagnostics in the private workspace. Never stage a device."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zlib import crc32

from build_ce_minimal import import_assembly, native_sections, pe_image
from build_ce_usb import prepare_h264_poc
from inspect_ce_pe import ROOT, inspect, rom_exports

CE = ROOT / 'src/ce'
WORK = ROOT.parent / 'Workspace'
OUT = WORK / 'astra43'
FF = WORK / 'accel9-ce/ffmpeg-7.1.1'
DEPS = Path(os.environ['LOCALAPPDATA']) / 'i30-gd13my/aare-build'
BASE = """GetModuleFileNameW CeGetVolumeInfoW FindFirstStore FindNextStore FindCloseStore
CreateFileW GetFileSize SetFilePointer ReadFile WriteFile FlushFileBuffers CloseHandle
GetTickCount ExitThread""".split()
EXTRAS = {
    'sw_decode_bench': """LocalAlloc LocalFree GlobalMemoryStatus GetIdleTime GetThreadTimes
        QueryPerformanceFrequency QueryPerformanceCounter Sleep GetFileAttributesW""",
    'gate0_probe': """GlobalMemoryStatus GetFileAttributesW GetLastError GetDiskFreeSpaceExW
        GetVersionExW GetSystemInfo GetSystemTime GetLocalTime GetTimeZoneInformation Sleep
        IsProcessorFeaturePresent GetSystemMetrics RegOpenKeyExW RegEnumKeyExW RegQueryValueExW
        RegCloseKey FindFirstFileW FindNextFileW FindClose LoadLibraryW FreeLibrary GetProcAddressW
        GetDesktopWindow GetWindow GetWindowThreadProcessId GetClassNameW""",
    'stock_dmb_dsp_probe': 'GlobalMemoryStatus GetFileAttributesW RegOpenKeyExW RegEnumKeyExW RegQueryValueExW RegCloseKey',
}


def vectors(tmp):
    import av
    from build_ce_ffmpeg9 import ce, decoder, planar_bytes, FIXTURE
    seq = [p for p, _ in ce.stress_frames(30, 12, motion=True)]
    assert len(seq) == 12 and sha256(b''.join(seq)).hexdigest() == FIXTURE
    d = decoder()
    yuv, uyvy = [], []
    rows = ['#define VECTOR_SHA "' + FIXTURE + '"']
    for i, p in enumerate(seq):
        f, = d.decode(av.Packet(p))
        assert not f.is_corrupt and (f.width, f.height) == (800, 480) and 0 < len(p) <= 65536
        raw = planar_bytes(f)
        packed = bytearray(768000)
        packed[1::2] = raw[:384000]
        for y in range(480):
            at = 384000+(y//2)*400
            for ch in (0, 1):
                j = y*1600+2*ch
                packed[j:j+1600:4] = raw[at:at+400]
                at += 96000
        yuv.append(crc32(raw))
        uyvy.append(crc32(packed))
        rows.append('static const uint8_t au%d[]={' % i + ','.join(map(str,p)) + '};')
    table = [crc32(bytes([i]), 0xffffffff) ^ 0xffffffff for i in range(256)]
    for k, v in [('crc_table',table), ('expected_i420',yuv), ('expected_uyvy',uyvy),
                 ('lengths', list(map(len, seq)))]:
        rows.append('static const unsigned %s[]={' % k + ','.join(map(str,v)) + '};')
    rows.append('static const uint8_t *const inputs[]={' + ','.join('au%d'%i for i in range(12)) + '};')
    (tmp/'vectors.h').write_text('\n'.join(rows))
    return seq[0], uyvy[0]


def scalar(tmp):
    vectors(tmp)
    for k in ['HAVE_NEON','HAVE_VFP','HAVE_VFPV3','CONFIG_GPL','CONFIG_NONFREE']:
        assert '#define '+k+' 0' in (FF/'config.h').read_text().splitlines(), k
    assert '--disable-asm --disable-neon --disable-vfp' in (FF/'config.h').read_text()
    libs = [FF/'libavcodec/libavcodec.a', FF/'libavutil/libavutil.a']
    assert [sha256(p.read_bytes()).hexdigest() for p in libs] == [
        '2fe796ad11330a96d9f76247e8d522f24205a267279f2723a6d4c1d2b5007ad3',
        '21e8dcaa8158d57a5eec4c738e3670afd8bf5ed498131ff3e0b6e3b10ee91aa8']
    # Reuse the existing error-strict decoder only. The EXE owns a bounded heap.
    s = (ROOT/'tests/ffmpeg_arm_probe.c').read_text()
    s = s[:s.index('#ifdef I30_CE_PE_BENCH')] + s[s.index('unsigned heap_used'):s.index('#include "../src/ce/')]
    s = s.replace('!(av_get_cpu_flags() & AV_CPU_FLAG_NEON)',
                  'av_get_cpu_flags() & (AV_CPU_FLAG_NEON | AV_CPU_FLAG_VFP | AV_CPU_FLAG_VFPV3)')
    assert 'brk_top' not in s and 'AV_CPU_FLAG_VFPV3' in s
    (tmp/'scalar.c').write_text('#define I30_CE_PE_BENCH 1\n'+s)
    h = prepare_h264_poc(DEPS/'h264bsd/src',tmp)
    return ['-I'+str(h), '-I'+str(FF), *sorted(h.glob('*.c')), tmp/'scalar.c',
            FF/'libavcodec/aom_film_grain.c', *libs]


def build(name, target, *, bench44=False, compare45=False, bench46=False, gate47=False):
    if gate47 and name in ('ddraw_caps','wave_caps'):
        api = BASE + ['GetFileAttributesW','GetLastError']
        api += (['LoadLibraryW','GetProcAddressW','FreeLibrary'] if name=='ddraw_caps' else
                ['waveOutGetNumDevs','waveOutGetDevCaps'])
    elif name=='arena48':
        api=BASE+'GlobalMemoryStatus GetFileAttributesW GetLastError LoadLibraryW GetProcAddressW FreeLibrary'.split()
    elif name=='ram44':
        api=BASE+'GlobalMemoryStatus GetStoreInformation GetSystemMemoryDivision GetFileAttributesW GetDiskFreeSpaceExW'.split()
    else:
        api=BASE+EXTRAS[name].split()
        if gate47:
            assert name=='gate0_probe'
            api += ('GetStoreInformation GetSystemMemoryDivision CeGetThreadQuantum '
                    'QueryPerformanceFrequency QueryPerformanceCounter').split()
    exports = rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS']))
    with TemporaryDirectory(dir=OUT) as root:
        tmp = Path(root)
        asm, ld, elf = tmp/'api.S', tmp/'gate.ld', tmp/'gate.elf'
        asm.write_text(import_assembly(exports,api))
        script = (CE/'ce_minimal.ld').read_text()
        ld.write_text(script.replace('*(.data .data.*)', 'BYTE(0) *(.data .data.*) *(.bss .bss.* COMMON)'))
        extra = []
        if name == 'sw_decode_bench':
            extra = scalar(tmp)
            if bench44:
                from build_gates44 import rgb_reference
                rgb_reference(tmp)
        elif name=='arena48':
            vectors(tmp)
        elif name == 'gate0_probe':
            b = DEPS/'bearssl-0.6'
            extra = ['-I'+str(b/'inc'), '-I'+str(b/'src'), b/'src/hash/sha2small.c',
                     b/'src/codec/enc32be.c', b/'src/codec/dec32be.c']
        elif name!='ram44' and not gate47:
            from gate43_dsp import fixture
            fixture(tmp, vectors(tmp))
        source = 'sw_decode_bench44' if bench44 else name
        if compare45:
            assert bench44 and name=='sw_decode_bench'
            source='compare45'
        abi=['-fshort-wchar','-fno-short-enums']
        if gate47:
            abi.append("-DGATE47")
        if bench46:
            assert bench44 and not compare45 and name=='sw_decode_bench'
            source='sw_decode_bench46'
            abi=['-fno-short-wchar','-fno-short-enums','-DSW46_UTF16','-Werror=incompatible-pointer-types',
                 '-Wl,--cref,-Map,'+str(target/'sw46.map')]
        cmd = [os.environ['GD13MY_HOME_CC'], '-mcpu=arm926ej-s','-marm','-mfloat-abi=soft',
               *abi,'-O3','-ffreestanding','-fno-strict-aliasing',
               '-ffunction-sections','-fdata-sections','-nostdlib','-static',
               '-I'+str(CE),'-I'+str(tmp),'-DTOOL="'+name+'"',
               f'-Wl,--gc-sections,-T,{ld}',asm,CE/'gates/gate.c',CE/f'gates/{source}.c',
               *extra,'-Wl,--start-group','-lm','-lc','-lgcc','-lnosys','-Wl,--end-group','-o',elf]
        subprocess.run(cmd, cwd=tmp, check=True)
        if bench46:shutil.copyfile(elf,target/"sw46.elf")
        if compare45:shutil.copyfile(elf,target.parent.parent/"compare45.elf")
        raw = pe_image(*native_sections(elf), api=api)
        exe = target/(name+'.exe')
        exe.write_bytes(raw)
        report = inspect(exe, exports)
        assert [s['name'] for s in report['imports']] == api
        (target/(name+'.log')).write_bytes(('OASIS43 '+name+' NEW\r\n').encode())
        print(name,len(raw),sha256(raw).hexdigest(),flush=True)
        return dict(bytes=len(raw),sha256=sha256(raw).hexdigest(),imports=api)


if __name__ == '__main__':
    if not __debug__ or len(sys.argv)<2 or not sys.argv[1].isalnum():
        raise ValueError('Use a fresh alphanumeric trial ID with assertions')
    bundle = OUT/sys.argv[1]
    folder = bundle/'USB/OASIS43'
    folder.mkdir(parents=True,exist_ok=False)
    results = {k:build(k,folder) for k in (sys.argv[2:] or EXTRAS)}
    (bundle/'abi.json').write_text(json.dumps(results,indent=2)+'\n')
    if 'sw_decode_bench' in results:
        shutil.copy(FF/'COPYING.LGPLv2.1',folder/'FFmpeg-LGPL.txt')
        shutil.copy(DEPS/'h264bsd/LICENSE.md',folder/'h264bsd.txt')
    if 'gate0_probe' in results:
        shutil.copy(DEPS/'bearssl-0.6/LICENSE.txt',folder/'BearSSL.txt')
    files = {p.relative_to(bundle/'USB').as_posix().lower():
             dict(bytes=p.stat().st_size,sha256=sha256(p.read_bytes()).hexdigest())
             for p in folder.iterdir()}
    (bundle/'manifest.json').write_text(json.dumps(dict(files=files),indent=2)+'\n')
