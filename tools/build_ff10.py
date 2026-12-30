"""Generate only the isolated AA test binaries in Workspace/accel11-usb."""
from pathlib import Path
import os
import shutil
from tempfile import TemporaryDirectory
from build_ce_ffmpeg_trial import patch
import build_ce_usb as build
import sys

WORK = Path('D:/GD13MY-Dev-Interim/Workspace')
OUT = WORK/'accel11-usb'


def _phone_header(packets):
    '''Produce only admission metadata. Raw input and pixels stay in memory.'''
    import av
    import re
    from hashlib import sha256
    from sps15 import inspect

    if not isinstance(packets, (list, tuple)) or len(packets) != 4 or any(
            type(p) is not bytes or not 0 < len(p) < 65536 for p in packets):
        raise ValueError('Expected four bounded access units')
    meta = inspect(packets[0])
    seq = meta['sps']
    if (not meta['idr'] or meta['first_slice'] != 'I' or seq['profile_idc'] != 66 or
            seq['level_idc'] != 31 or seq['max_num_ref_frames'] != 1 or
            seq['coded'] != [800, 480] or seq['visible'] != [800, 480] or
            not seq['frame_mbs_only'] or meta['pps']['cabac']):
        raise ValueError('Expected the 800x480 baseline 3.1 phone profile')

    ref = av.CodecContext.create('h264', 'r')
    ref.thread_count = 1
    sums, fingerprints = [], []
    for i, packet in enumerate(packets):
        nals = re.split(rb'\x00\x00+\x01', packet)
        if nals[0] or not all(nals[1:]):
            raise ValueError('Expected Annex B')
        kinds = {n[0] & 31 for n in nals[1:]}
        if (not kinds <= {1, 5, 6, 7, 8, 9, 12} or
                (kinds & {1, 5, 7, 8}) != ({1} if i else {5, 7, 8})):
            raise ValueError('Expected one IDR and three P pictures')
        frame, = ref.decode(av.Packet(packet))
        if (frame.is_corrupt or frame.interlaced_frame or frame.format.name != 'yuv420p' or
                (frame.width, frame.height) != (800, 480) or frame.pict_type != (2 if i else 1)):
            raise ValueError('Unexpected reference picture')
        # Stock output repeats each chroma row twice. Its first picture
        # initializes the reference but the external surface is black.
        packed = bytearray(b'\x80\x10' * (800 * 480))
        if i:
            for plane, offset, step in zip(frame.planes, (1, 0, 2), (2, 4, 4)):
                raw = bytes(plane)
                for y in range(480):
                    pos = (y if step == 2 else y//2) * plane.line_size
                    packed[y*1600+offset:(y+1)*1600:step] = raw[pos:pos+plane.width]
        checksum = 2166136261
        for x in packed:
            checksum = ((checksum ^ x) * 16777619) & 0xffffffff
        sums.append(hex(checksum)+'U')
        fingerprints.append('{' + ','.join(map(str, sha256(packet).digest())) + '}')
    if ref.decode(None):
        raise ValueError('Unexpected pending frames')
    return ('static const unsigned stock_sizes[] = {' + ','.join(str(len(x)) for x in packets) + '};\n'
            'static const uint8_t stock_sha256[4][32] = {' + ','.join(fingerprints) + '};\n'
            'static const uint32_t stock[4] = {' + ','.join(sums) + '};\n')


def compile_phone(packets, output_root):
    '''Call only inside a fresh TemporaryDirectory owned by the caller.'''
    from tempfile import gettempdir
    dest = Path(output_root).resolve(strict=True)
    if (not __debug__ or dest.parent != Path(gettempdir()).resolve() or not dest.name.startswith('tmp')
            or not dest.is_dir() or any(dest.iterdir())):
        raise ValueError('Use an empty TemporaryDirectory under the process temp root')
    header = _phone_header(packets)
    saved = build.ROOT, build.VIDEO_API, sys.argv
    try:
        compile_test('stock21', _private=(dest, header))
    finally:
        build.ROOT, build.VIDEO_API, sys.argv = saved
    return dest/'isolated-field-diagnostic-vid1-stock-batch'


def arithmetic92(path):
    """Exact fallback for the color trial in a temporary source copy."""
    if path.resolve()==(Path(__file__).resolve().parents[1]/'src/ce/ce_aa_bgra.h'):
        raise ValueError('temporary source required')
    header=path.read_text(encoding='ascii')
    ramp=header[header.index('#define I30_RAMP'):header.index('\n}',header.index('#define I30_RAMP'))]
    patch(path,[(ramp,'''    const unsigned biased=(unsigned)value >> 8;
    return biased<288 ? 0 : biased>543 ? 255 : biased-288;''')])


def compact92(path):
    if path.resolve()==(Path(__file__).resolve().parents[1]/'src/ce/ce_aa_bgra.h'):
        raise ValueError('temporary source required')
    patch(path,[('optimize("O2")))\nvoid i30_bgra_blocks(', 'optimize("Os")))\nvoid i30_bgra_blocks(')])


def compile_test(mode, *, small_au=False, large_read=False, _private=None, strict57=None, fusion58=False, trace58=False, tail59=False, reclaim59=False, prompt59=False, guide60=False, status61=False, observe61=False, route62=False, idle62=False, stage64=None, route77=False, lc78=False, prefix81=False, borrow83=False, transition83=False, borrow85=False, poll86=False, setup86=False, fence87=False, open87=False, sw88=False, _bench89=None, _flow89=None, _bt90=False, _external91=False, _why92=False, _packed92=False, _prompt92=False, _carry93=False, _pressure94=False, _retry94=False, _ready95=False, _navi95=False, _prime95=False, _combined95=False, _ring95=False, _ahead96=False, _returned96=False, _drain96=False, _route96=False):
    if _route96 and not _drain96:
        raise ValueError('isolated route observation requires drain profile')
    if _drain96 and not _returned96:
        raise ValueError('PC drain requires the returned-header trial')
    if _returned96 and not _ahead96:
        raise ValueError('PC returned headers require the ahead trial')
    if _ahead96 and not _ring95:
        raise ValueError('PC initial prompt requires ring ownership')
    if _ring95 and not _combined95:
        raise ValueError('PC52 ring trial requires the isolated combined comparison')
    if _combined95 and not _prime95:
        raise ValueError('PC52 combined focus requires the isolated priming trial')
    if _prime95 and not _navi95:
        raise ValueError('PC-only guidance staging requires navigation focus')
    if _navi95 and not _ready95:
        raise ValueError('PC-only navigation focus requires the bounded mixer')
    if _ready95 and not _retry94:
        raise ValueError('PC mixer readiness requires bounded WaveOut retry')
    if _retry94 and not _pressure94:
        raise ValueError('WaveOut retry requires the PC pressure trial')
    if _pressure94 and not _carry93:
        raise ValueError('bounded PC pressure trial requires the external guidance candidate')
    if _carry93 and not _prompt92:
        raise ValueError('PC guidance carry requires prompt trial')
    if _prompt92 and not _packed92:
        raise ValueError('isolated packed PC prompt trial only')
    if _packed92 and not _why92:
        raise ValueError('packed PC desktop requires the BT exit report and external route')
    if _why92 and not _external91:
        raise ValueError('exit report requires the external PC desktop')
    if _external91 and (not _bt90 or idle62 or not route77 or not strict57):
        raise ValueError('external music requires the isolated enrolled desktop')
    if _bt90 and (not sw88 or _flow89 or _bench89 or
                  OUT != WORK/('astra90/route96' if _route96 else 'astra90/drain96' if _drain96 else 'astra90/returned96' if _returned96 else 'astra90/ahead96' if _ahead96 else 'astra90/ring95' if _ring95 else 'astra90/combined95' if _combined95 else 'astra90/prime95' if _prime95 else 'astra90/navi95' if _navi95 else 'astra90/ready95' if _ready95 else 'astra90/retry94' if _retry94 else 'astra90/pressure94' if _pressure94 else 'astra90/carry93' if _carry93 else 'astra90/prompt92' if _prompt92 else 'astra90/packed92' if _packed92 else 'astra90/why92' if _why92 else 'astra90/external91' if _external91 else 'astra90/idle' if idle62 else 'astra90/bt') or OUT.exists()):
        raise ValueError('fresh enrolled PC software guest only')
    # Only the existing temporary mutual-TLS peer may compose the guidance
    # pressure fixture with the observed external music route. No desktop,
    # installation, device or reusable enrolled output is accepted here.
    look149 = _flow89 == 'look149'
    recycle147 = look149 or _flow89 == 'recycle147'
    fair144 = recycle147 or _flow89 == 'fair144'
    slice154 = _flow89 == 'slice154'
    long152 = slice154 or _flow89 == 'long152'
    boundary151 = long152 or _flow89 == 'boundary151'
    lease141 = fair144 or boundary151 or _flow89 in ('lease141','ten143')
    nine135 = fair144 or _flow89 == 'lease141' or _flow89 in ('nine135','ninepacket139')
    packet136 = lease141 or _flow89 in ('packet136','ninepacket139')
    queue132 = nine135 or packet136 or _flow89 == 'queue132'
    serial128 = queue132 or _flow89 == 'serial128'
    scan127 = serial128 or _flow89 == 'scan127'
    prime125 = scan127 or _flow89 == 'prime125'
    commit123 = prime125 or _flow89 == 'commit123'
    deep121 = commit123 or _flow89 == 'deep121'
    refill120 = deep121 or _flow89 == 'refill120'
    guidance117 = refill120 or _flow89 == 'guidance117'
    packed_worker106 = _flow89 == 'packed106'
    worker105 = guidance117 or packed_worker106 or _flow89 == 'worker105'
    pressure_peer102 = worker105 or _flow89 in ('pair102','retire102')
    retire_peer102 = worker105 or _flow89 == 'retire102'
    if pressure_peer102:
        if not (_bench89 and sw88 and lc78 and status61 and route77 and strict57 and
                not _bt90 and not idle62 and prompt59 and reclaim59 and observe61 and
                not guide60 and not _packed92 and not _route96):
            raise ValueError('isolated guidance and closed SW peer required')
        # Preserve the external guidance stack while enabling the existing
        # single-credit video worker in the private guest only.
        _flow89 = 'retire' if worker105 else None
    copy173 = _flow89 == 'copy173'
    route170 = copy173 or _flow89 == 'route170'
    route_peer96 = route170 or _flow89 == 'route96'
    if route_peer96:
        if not (_bench89 and sw88 and lc78 and status61 and route77 and not _bt90):
            raise ValueError('route96 requires the closed software guest and observation lease')
        _flow89 = 'retire'
    bus_tail92 = _flow89 == 'drainbus92'
    if bus_tail92:
        _flow89 = 'drain92'
    if _flow89 is not None and (_bench89 is None or _flow89 not in ('drain92','uydirect92','lead','plane','retire','yield','prime92','gap92','color92','uy92','inline90','fair90')):
        raise ValueError('receive trial requires the isolated .061 virtual peer')
    if _bench89 is not None:
        if (not sw88 or not strict57 or OUT.parent!=WORK/'astra89' or not OUT.name.startswith('mtls89-')
                or OUT.resolve()!=OUT or _bench89!=OUT/'public89.json' or _bench89.resolve()!=_bench89):
            raise ValueError('benchmark requires private SW-only temporary build')
    if sw88 and not (open87 and fusion58 and stage64=='late71' and strict57 and route62 and not guide60):
        raise ValueError('A010 PC software profile requires reviewed open87 and navigation ownership')
    if open87 and not fence87: raise ValueError('open87 needs fence87')
    if fence87 and not setup86: raise ValueError('fence87 needs setup86')
    if setup86 and not poll86: raise ValueError('setup86 needs poll86')
    if poll86 and not borrow85: raise ValueError('poll86 needs borrow85')
    if borrow85 and not borrow83: raise ValueError('borrow85 needs borrow83')
    if transition83 and not (borrow83 and route62): raise ValueError('transition83 needs borrow83 and route62')
    if borrow83 and not prefix81: raise ValueError('borrow83 needs prefix81')
    if prefix81 and not lc78: raise ValueError('prefix81 needs the late71 PC candidate')
    if lc78 and (stage64!='late71' or not route77 or guide60):
        raise ValueError('78 requires the enrolled AAC worker and WaveOut observer')
    if route77 and (not status61 or stage64 not in ("late71","gain74")):
        raise ValueError("77 needs the profiled PC runtime")
    gain74 = stage64 == 'gain74'
    guide73 = stage64 == 'guide73' or gain74
    if guide73:
        if not guide60 or route62 or idle62:
            raise ValueError('guide73 needs the enrolled base with music omitted')
        stage64 = 'late71'
    split70 = stage64 in ('split70','late71')
    late71 = stage64 == 'late71'
    peer70 = split70 or stage64 == 'peer70'
    admit68 = peer70 or stage64 == 'admit68'
    if admit68:
        stage64 = 'refill'
    if stage64 is not None and (stage64 not in ('wave','null','overlap','worker','notify','duplex','pump','edge','publish','relief','refill') or not observe61 or not fusion58 or not trace58 or (guide60 and not guide73)):
        raise ValueError('64 requires a traced, enrolled PC AAC guest')
    if route62 and not observe61: raise ValueError('route62 requires observed PC ownership')
    if observe61 and not status61:
        raise ValueError('ownership trace needs status61')
    if status61 and not (prompt59 and fusion58 and strict57 is not None):
        raise ValueError('61 requires enrolled PC fusion and guidance')
    if guide60 and not prompt59:
        raise ValueError("guide60 needs the tested guidance queue and pinned PC audio path")
    if prompt59 and (not reclaim59 or tail59):
        raise ValueError("prompt59 requires the original USB path and WaveOut recovery")
    if reclaim59 and not (fusion58 and trace58):
        raise ValueError("reclaim59 needs a traced PC fusion guest")
    if tail59 and not fusion58:
        raise ValueError("tail59 requires enrolled PC fusion58")
    if trace58 and not fusion58:
        raise ValueError("audio stall probe requires PC fusion58")
    if _private and mode != 'stock21':
        raise ValueError('Private replay requires stock21')
    destination = _private[0] if _private else OUT/mode
    if not __debug__ or mode not in ('planar','packed','mic','single','control14','recheck14','pause14','lower14','fallback15','fallback15g','return15','return16','guard16','stock21','stream23') or OUT.resolve()!=OUT or destination.exists() and any(destination.iterdir()):
        raise ValueError('Choose a fresh, local experiment')
    deps = WORK/'work/renew-26-rear-nav-check/dependencies'
    with TemporaryDirectory() as root:
        src = Path(root)/'src/ce'
        shutil.copytree(build.ROOT/'src/ce',src)
        shutil.copy(build.ROOT/'tests/ff10_ce.inc',src)
        if _flow89=='drain92':
            shutil.copy(build.ROOT/'tests/drain92.inc',src)
            if bus_tail92:
                unit=src/'drain92.inc'
                unit.write_bytes(b'#define OASIS_BUS_TAIL92 1\n'+unit.read_bytes())
            patch(src/'ce_aa_projection.c',[
                ('static MMRESULT submit_pcm(', '#include "drain92.inc"\nstatic MMRESULT submit_pcm('),
                ('                exit_reason = graceful ? 2U : 3U;',
                 '                if (graceful) drain92(&video);\n                exit_reason = graceful ? 2U : 3U;')])
        if _packed92 or pressure_peer102 or _flow89 in ('uy92','uydirect92','drain92'):
            arithmetic92(src/'ce_aa_bgra.h')
            compact92(src/'ce_aa_bgra.h')
            shutil.copy(build.ROOT/'tests/uy92.inc',src)
            patch(src/'ff10_ce.inc',[('static int ff10_copy(','''int ff10_uy92(I30Video *decoder, uint8_t *dst)
{
    return decoder && decoder->ff10==2 && ff10_pack && ff10_pack(dst,768000U,1600U);
}

static int ff10_copy(''')])
            patch(src/'ce_aa_projection.c',[
                ('static int present_i420(', '#include "uy92.inc"\nstatic int present_i420('),
                ('    return present_ddraw(context, geometry, pixels, I30_DDRAW_FRAME_TAG);',
                 '''    int result=packed92(context,geometry,pixels);
    if (result) return result;
    return present_ddraw(context, geometry, pixels, I30_DDRAW_FRAME_TAG);''')])
        if _flow89=='color92':
            # This test pair uses a private synchronous color operation. Zero
            # capacity cannot authorize a write through the ordinary packed ABI.
            decl='static FF10Pack ff10_pack __attribute__((section(".data"))) = 0;'
            typedef='typedef int (*FF10Pack)(uint8_t *, unsigned, unsigned);'
            patch(src/'ff10_ce.inc',[(decl,''),(typedef,'')])
            # Keep the ARM fallback in the same CE footprint. Its biased
            # 8-bit saturation has an exact arithmetic form without a table.
            arithmetic92(src/'ce_aa_bgra.h')
            patch(src/'ce_aa_video.c',[
                ('static int paint_from_yuv_bgra(',typedef+'\n'+decl+'\nstatic int paint_from_yuv_bgra('),
                ('        i30_bgra_blocks(geometry->coded_w, geometry->coded_h, data, pixels);',
                 '''        if (video->ff10!=2 || !ff10_pack || geometry->coded_w!=800 ||
            geometry->coded_h!=480 || !ff10_pack((uint8_t *)pixels,0,(uintptr_t)data))
            i30_bgra_blocks(geometry->coded_w, geometry->coded_h, data, pixels);''')])
        if strict57 is not None:
            # Strict enrolled TLS translation unit, inside the isolated PC
            # stream23 build only. The VID1 unit retains ALL its PC gates.
            from oasis40_package import BINDING
            from hashlib import sha256
            if mode!='stream23' or _private or small_au or large_read:
                raise ValueError('strict57 requires plain stream23')
            identity=build.device_identity_header(strict57)
            if not identity.startswith('#define OASIS_CARSERVICE ') or sha256(identity.encode('ascii')).hexdigest()!=BINDING:
                raise ValueError('unexpected offline enrollment')
            if _bench89 is not None:
                # Ephemeral virtual phone only. Compile the same CA + client + O/EKU
                # checks. The original pinned profile remains mandatory and unchanged.
                identity=build.device_identity_header(_bench89)
                if not identity.startswith('#define OASIS_CARSERVICE '):
                    raise ValueError('expected temporary mutual TLS enrollment')
            (src/'oasis_identity.h').write_text(identity,encoding='ascii')
            unit=src/'ce_aa_tls.c'
            unit.write_bytes(b'#define I30_DEVICE_BUILD 1\n#define OASIS_ENROLLED 1\n'+unit.read_bytes())
        if fusion58:
            if mode != 'stream23' or strict57 is None:
                raise ValueError("fusion58 requires enrolled PC stream23")
            # No device/worker flags in the VID1 or projection translation units.
            # Use the shared mixer directly; all driver and PC marker gates remain.
            def define(unit, names):
                path = src / unit
                flags = ''.join('#define ' + name + ' 1\n' for name in names.split())
                path.write_bytes(flags.encode('ascii') + path.read_bytes())

            if stage64:
                define('ce_aa_usb_client.c','OASIS_STAGE64')
                define('ce_aa_projection.c','OASIS_STAGE64')
                define('ce_aa_tls.c','OASIS_STAGE64')
                if stage64 == 'refill' and late71:
                    define('ce_aa_projection.c','OASIS_LATE71')
                if gain74:
                    define('ce_aa_projection.c','OASIS_GAIN74')
                if split70:
                    define('ce_aa_projection.c','OASIS_SPLIT70 I30_VIDEO_WORKER')
                if peer70:
                    define('ce_aa_projection.c','OASIS_PEER70')
                    define('ce_aa_usb_client.c','OASIS_PEER70')
                if admit68:
                    define('ce_aa_projection.c','OASIS_ADMIT68')
                if stage64=='edge':
                    define('ce_aa_tls.c','OASIS_EDGE65')
                if stage64=='refill':
                    define('ce_aa_projection.c','OASIS_REFILL66')
                if stage64=='relief':
                    define('ce_aa_projection.c','OASIS_RELIEF66')
                if stage64 in ('publish','relief','refill'):
                    define('ce_aa_tls.c','OASIS_PUBLISH66')
                    define('ce_aa_projection.c','OASIS_PUBLISH66')
                if stage64 in ('pump','publish','relief','refill'):
                    define('ce_aa_projection.c','OASIS_PUMP65')
                if stage64 in ('duplex','pump','edge','publish','relief','refill'):
                    define('ce_aa_usb_client.c','OASIS_DUPLEX65')
                if stage64 in ('notify','duplex','pump','edge','publish','relief','refill'):
                    define('ce_aa_usb_client.c','OASIS_NOTIFY65')
                if stage64 in ('worker','notify','duplex','pump','edge','publish','relief','refill'):
                    build.DRIVER_API += ('CreateThread',)
                    define('ce_aa_projection.c','OASIS_WORK65')
                if stage64 in ('overlap','worker','notify','duplex','pump','edge','publish','relief','refill'):
                    define('ce_aa_usb_client.c','OASIS_OVERLAP64')
                if stage64=='null':
                    define('ce_aa_projection.c','OASIS_NULL64')
            if idle62:
                if not route62 or not observe61 or not status61:
                    raise ValueError("idle62 requires route62/status61/observe61")
                define('ce_aa_projection.c','OASIS_IDLE62')
            if route62:
                define('ce_aa_native_display.cpp','OASIS_ROUTE62')
                if transition83: define('ce_aa_native_display.cpp','OASIS_TRANSITION83')
            if status61:
                define('ce_aa_projection.c','OASIS_STATUS61 OASIS_RESUME61')
                if observe61: define('ce_aa_projection.c','OASIS_OBSERVE61')
                if route77: define('ce_aa_projection.c','OASIS_ROUTE77')
                if lc78:
                    if prefix81: define('ce_aa_usb_client.c','OASIS_PREFIX81')
                    if borrow83: define('ce_aa_usb_client.c','OASIS_BORROW83')
                    if borrow85: define('ce_aa_usb_client.c','OASIS_BORROW85')
                    if poll86: define('ce_aa_usb_client.c','OASIS_POLL86')
                    if setup86: define('ce_aa_usb_client.c','OASIS_SETUP86')
                    if fence87: define('ce_aa_usb_client.c','OASIS_FENCE87')
                    if open87: define('ce_aa_projection.c','OASIS_OPEN87')
                    define('ce_aa_projection.c','OASIS_LC78')
                    define('ce_aa_projection.c','OASIS_LEASE78')
            if guide60:
                for name in ('ce_aa_projection.c','ce_aa_tls.c'):
                    define(name,'OASIS_GUIDE60')
            if prompt59:
                define('ce_aa_projection.c','OASIS_PROMPT59')
            if reclaim59:
                define('ce_aa_projection.c','OASIS_RECLAIM59')
            if tail59:
                define('ce_aa_usb_client.c','OASIS_TAIL59')
            if trace58:
                define('ce_aa_projection.c','OASIS_STALL58')
            shared = 'OASIS_GRACE19 OASIS_OWNER54 OASIS_CLAIM56 OASIS_EXIT55'
            define('ce_aa_native_display.cpp', shared + ' OASIS_RECHECK55 OASIS_CONTACT_RELEASE')
            for name in ('ce_aa_projection.c', 'ce_aa_tls.c', 'ce_wave.c',
                         'ce_aa_usb_client.c', 'aa_wire.c'):
                define(name, shared + """
                    OASIS_FUSION58 I30_SHARED_AUDIO OASIS_DEV48 OASIS_DEV49
                    OASIS_LC50 OASIS_LC_REJOIN50 OASIS_PACE51 OASIS_CADENCE51
                    OASIS_COMPACT54 OASIS_RETIRE56 OASIS_FOCUS57 OASIS_RECOVER51
                    OASIS_PLAYBACK_FOUR OASIS_JOIN_20 OASIS_PAIR_MULTIBLOCK
                    OASIS_MEDIA_BURST OASIS_PCM_WINDOW OASIS_MEDIA_REJOIN
                    I30_RETURN15_TRIAL OASIS_PROMPT_GAP OASIS_A009""")
                unit = src / name
                unit.write_bytes(b'#define OASIS_AUDIO50 4\n' + unit.read_bytes())
        if mode in ('return15','return16'):
            unit=src/'ce_aa_projection.c'
            unit.write_bytes(b'#define I30_RETURN15_TRIAL 1\n'+unit.read_bytes())
        if mode=='return16':
            unit.write_bytes(b'#define I30_TRACE16 1\n'+unit.read_bytes())
        if mode=='lower14':
            # Isolated bench only. Reduce the priority of our own session thread
            # by one, never alter the camera, display owner or any OEM thread.
            build.NATIVE_API += ('CeGetThreadPriority','CeSetThreadPriority')
            start = 'state->worker = CreateThread(nullptr, 0, run_usb, state, 0, nullptr);'
            patch(src/'ce_aa_native_display.cpp',[
                ('void (*GetProcAddressW(', '''int CeGetThreadPriority(CE_HANDLE);
int CeSetThreadPriority(CE_HANDLE, int);
void (*GetProcAddressW('''),
                (start, start + r'''
        if (state->worker) {
            int before = CeGetThreadPriority(state->worker);
            if (before >= 248 && before <= 253 &&
                CeSetThreadPriority(state->worker, before + 1) &&
                CeGetThreadPriority(state->worker) == before + 1)
                OutputDebugStringW(L"FF10 session lowered one step.\r\n");
            else
                OutputDebugStringW(L"FF10 session priority unverified.\r\n");
        }''')])
        if mode=='pause14':
            # One scheduler opportunity after a complete synchronous decode.
            # No live surface, exported plane pointer or wire credit yet.
            patch(src/'ff10_ce.inc',[
                ('    ff10_planes = planes;', '    extern void Sleep(uint32_t);\n    Sleep(1);\n    ff10_planes = planes;')])
        if mode=='single':
            # Real USBD may not dispatch both interfaces. Bench-only until it does.
            patch(src/'ce_aa_usb_client.c',[
                ('if (data) {\n#ifdef I30_FIELD_DIAGNOSTICS',
                 'if (data && data == interface) {\n#ifdef I30_FIELD_DIAGNOSTICS')])
        if mode=='mic':
            # BT-priority negative control for playback only. Keep the original
            # capture capability query, USB-audio route and focus protocol.
            patch(src/'ce_aa_tls.c',[
                ('playback = !usb_audio || i30_playback_query(WAVE_MAPPER)',
                 'playback = usb_audio && i30_playback_query(WAVE_MAPPER)')])
        if mode in ('fallback15','fallback15g'):
            # Archived fault-injection controls only, never a phone or release build.
            unit=src/'experiments/ce_dsp_video.c'
            unit.write_bytes(b'#define I30_VID1_SYNTHETIC_TEST 1\n'+unit.read_bytes())
        dsp = mode in ('fallback15','fallback15g','guard16','stock21','stream23')
        if mode=='stream23':
            # Each replay packet is a complete, length-delimited AU.
            patch(src/'ff10_ce.inc', [('if (video->ff10 == 1 && (n > 524288 || (replay &&\n'
                                       '        (n > 16384 || !ff10_headers(data,n))))) {',
                                       'if (video->ff10 == 1 && n > 524288) {')])
        if mode=='fallback15g':
            shutil.copy(build.ROOT/'tests/replay_fallback15.inc',src/'experiments')
            patch(src/'experiments/ce_dsp_video.c',[
                ('unsigned history_size,', 'unsigned au_bytes[4], au_count, aggregate;\n    unsigned history_size,'),
                ('static int fallback(', '#include "replay_fallback15.inc"\nstatic int fallback('),
                ('const int replay = video->history_size ?\n'
                 '        software(context, video->history, video->history_size, 0) : 0;',
                 'const int replay = replay15(video,context,software);'),
                ('if (!picture) {','if (!picture) {\n        video->aggregate = 1;'),
                ('video->pending_offset = video->history_size;',
                 'remember15(video, size + (can_restart ? restart_size : 0), can_restart);\n'
                 '    video->pending_offset = video->history_size;')])
            patch(src/'ce_aa_video.c',[
                ('display ? out->target : 0, bytes, size, !display',
                 'display > 0 ? out->target : 0, bytes, size, display < 0 ? 2 : !display')])
            patch(src/'ff10_ce.inc', [('(replay &&','(replay == 1 &&')])
        if dsp:
            patch(src/'experiments/ce_dsp_video.c',[
                ('Switching to h264bsd.', 'Entering software fallback.'),
                ('DSP switching to h264bsd.', 'DSP entering software fallback.')])
            # VID1 already supplies UYVY. Permit planar packets only from
            # this private synchronous FF10 publisher on the DSP setting.
            patch(src/'ce_aa_projection.c',[
                ('video->acceleration == I30_ACCEL_DSP && tag == I30_DDRAW_UYVY_TAG',
                 'video->acceleration == I30_ACCEL_DSP && (tag == I30_DDRAW_UYVY_TAG || '
                 '(tag == I30_DDRAW_FRAME_TAG && !pixels))')])
        selector = 'I30_ACCEL_DSP' if dsp else 'I30_ACCEL_DDRAW'
        if mode=='stream23':
            selector = '(I30_ACCEL_DSP) || acceleration == I30_ACCEL_DDRAW'
        request = 'video->dsp_requested = acceleration == I30_ACCEL_DSP;'
        patch(src/'ce_aa_video.c',[
            ('struct I30Video {','static void ff10_stop(I30Video *);\nstruct I30Video {\n'
             '    uint8_t *ff10_data;\n    unsigned ff10, ff10_header, ff10_shown;'),
            ('video->picture = 0;', '''video->picture = 0;
    video->ff10 = acceleration == '''+selector+''';
    video->ff10_data = 0;
    video->ff10_header = video->ff10_shown = 0;'''),
            ('IsProcessorFeaturePresent(I30_PF_ARM_NEON) ?', '0 ?'),
            (request,request if dsp else 'video->dsp_requested = 0;'),
            ('i30_dsp_video_close(video->dsp);','ff10_stop(video);\n        i30_dsp_video_close(video->dsp);'),
            ('typedef struct DspOutput {',('#define FF10_PACKED 1\n' if mode=='packed' else '')+
             ('#define FF10_DSP_FALLBACK 1\n' if dsp else '')+'#include "ff10_ce.inc"\ntypedef struct DspOutput {'),
            ('return decode_software(out->video,','return ff10_decode(out->video,')])
        patch(src/'ce_aa_native_display.cpp',[
            ('state->ddraw_neon = IsProcessorFeaturePresent(I30_PF_ARM_NEON) != 0;', 'state->ddraw_neon = false;')])
        tag = 'I30_DDRAW_UYVY_TAG' if mode=='packed' else 'I30_DDRAW_FRAME_TAG'
        if large_read:
            patch(src/'ce_aa_usb_client.c', [('USB_BATCH_BYTES = 4096','USB_BATCH_BYTES = 8192')])
        if small_au:
            patch(src/'ce_aa_video.c', [
                ('    uint8_t *ff10_data;', '    unsigned ff10_capacity;\n    uint8_t *ff10_data;'),
                ('#include "ff10_ce.inc"', '#define OASIS_SMALL_AU19 1\n#include "ff10_ce.inc"')])
        patch(src/'ce_aa_projection.c',[
            ('static int present_ddraw(','extern int ff10_present_packet(uint8_t *, unsigned);\nstatic int present_ddraw('),
            ('__builtin_memcpy(video->ddraw_frame + sizeof(*geometry), pixels, size);',
             '''if (pixels) {
            __builtin_memcpy(video->ddraw_frame + sizeof(*geometry), pixels, size);
        } else if (tag != TRIAL_TAG ||
                   !ff10_present_packet(video->ddraw_frame + sizeof(*geometry), size)) {
            return 0;
        }'''.replace('TRIAL_TAG',tag))])
        if sw88:
            # Use the same FF10 planar publisher as the PC SW branch. Never
            # compile the VID1 adapter into an OEM-cycle candidate, even if
            # a previous session left a marker or preference behind.
            (src/'experiments/ce_dsp_video.c').write_text(
                '#undef I30_VID1_STREAM23\n#define I30_DEVICE_BUILD 1\n#include "../ce_dsp_blocked.c"\n', encoding='ascii')
            define('ce_aa_projection.c', 'OASIS_PC_SW88')
            if _bt90:
                define('ce_aa_tls.c','OASIS_SW_BT90')
                if _external91:
                    for name in ('ce_aa_tls.c','ce_aa_projection.c'):
                        define(name,'OASIS_EXTERNAL91')
                    if _why92:
                        define('ce_aa_projection.c','OASIS_WHY92')
                    if _prompt92:
                        define('ce_aa_projection.c','OASIS_PROMPT92')
                        if _carry93:
                            define('ce_aa_projection.c','OASIS_CARRY93')
                            if _pressure94:
                                define('ce_aa_projection.c','OASIS_FLOW94')
                                if _retry94:
                                    define('ce_aa_projection.c','OASIS_RETRY94')
                                    if _ready95:
                                        define('ce_aa_projection.c','OASIS_READY95')
                                        if _navi95:
                                            define('ce_aa_projection.c','OASIS_NAVI95')
                                            if _prime95:
                                                define('ce_aa_projection.c','OASIS_STAGE95 OASIS_PRIME95')
                                                if _combined95:
                                                    define('ce_aa_projection.c','OASIS_COMBINED95')
                                                    if _ring95:
                                                        define('ce_aa_projection.c','OASIS_RING95')
                                                        if _ahead96:
                                                            define('ce_aa_projection.c','OASIS_START96 OASIS_AHEAD96')
                                                            if _returned96:
                                                                define('ce_aa_projection.c','OASIS_RETURNED96')
                                                                if _drain96:
                                                                    define('ce_aa_projection.c','OASIS_DRAIN96')
                                                                    if _route96:
                                                                        define('ce_aa_projection.c','OASIS_ROUTE96_PUBLISH')
            if pressure_peer102:
                define('ce_aa_tls.c','OASIS_SW_BT90 OASIS_EXTERNAL91')
                define('ce_aa_projection.c',"""
                    OASIS_EXTERNAL91 OASIS_WHY92 OASIS_PROMPT92 OASIS_CARRY93
                    OASIS_FLOW94 OASIS_RETRY94 OASIS_READY95 OASIS_NAVI95
                    OASIS_STAGE95 OASIS_PRIME95 OASIS_COMBINED95 OASIS_RING95
                    OASIS_START96 OASIS_AHEAD96 OASIS_RETURNED96 OASIS_DRAIN96
                    OASIS_BOTH97 OASIS_ROUTE96_PUBLISH""")
                if retire_peer102:
                    define('ce_aa_projection.c','OASIS_RETIRE100')
                if guidance117:
                    define('ce_wave.c','OASIS_CLOSED117')
                    define('ce_aa_projection.c','OASIS_CLOSED117 OASIS_REACQUIRE182')
                if refill120:
                    define('ce_aa_projection.c','OASIS_REFILL120')
                if deep121:
                    # Only these owners access I30Playback. The enrolled TLS
                    # unit only queries formats and retains its device guard.
                    define('ce_wave.c','OASIS_DEEP121')
                    define('ce_aa_projection.c','OASIS_DEEP121')
                if commit123:
                    define('ce_aa_projection.c','OASIS_COMMIT123')
                if slice154:
                    define('ce_aa_projection.c','OASIS_SLICE154')
                if long152:
                    define('ce_aa_projection.c','OASIS_LONG152')
                if boundary151:
                    define('ce_aa_projection.c','OASIS_BOUNDARY151')
                if prime125:
                    define('ce_aa_projection.c','OASIS_PRIME125')
                if scan127:
                    define('ce_aa_projection.c','OASIS_SCAN127')
                if serial128:
                    define('ce_aa_projection.c','OASIS_SERIAL128')
                if queue132:
                    define('ce_wave.c','OASIS_QUEUE132')
                    define('ce_aa_projection.c','OASIS_QUEUE132')
                if nine135:
                    define('ce_wave.c','OASIS_NINE135')
                    define('ce_aa_projection.c','OASIS_NINE135')
                if lease141:
                    define('ce_wave.c','OASIS_LEASE141')
                if fair144:
                    define('ce_aa_projection.c','OASIS_FAIR144')
                if look149:
                    define('ce_aa_projection.c','OASIS_LOOK149')
                if recycle147:
                    define('ce_wave.c','OASIS_RECYCLE147')
                    define('ce_aa_projection.c','OASIS_RECYCLE147')
                if packed_worker106:
                    define('ce_aa_projection.c','OASIS_PACK106')
            if route_peer96:
                define('ce_aa_projection.c','OASIS_ROUTE96_PUBLISH')
                if route170:
                    # Only the native wave backend has device ownership semantics.
                    # Keep the PC decoder, TLS profile and blocked DSP adapter.
                    define('ce_wave.c','I30_DEVICE_BUILD I30_DEVICE_ROUTE_STATUS')
                    define('ce_aa_projection.c','OASIS_SW_ROUTE170')
                    if copy173:
                        define('ce_aa_projection.c','OASIS_SW_COPY173')
            if _flow89=='lead':
                define('ce_aa_tls.c','OASIS_LEAD89')
            elif _flow89 in ('plane','retire','yield','prime92','gap92','color92','uy92','inline90','fair90'):
                if _flow89 in ('retire','yield','prime92','gap92','color92','uy92','inline90','fair90'):define('ce_aa_projection.c','OASIS_JOIN89')
                if _flow89=='yield':define('ce_aa_projection.c','OASIS_YIELD89')
                if _flow89=='prime92':define('ce_aa_projection.c','OASIS_PRIME92')
                if _flow89=='gap92':define('ce_aa_projection.c','OASIS_GAP92')
                if _flow89 in ('inline90','fair90'):define('ce_aa_projection.c','OASIS_INLINE90')
                if _flow89=='fair90':define('ce_aa_projection.c','OASIS_FAIR90')
                define('ce_aa_video.c','OASIS_PLANE89')
                define('ce_aa_projection.c','OASIS_PLANE89')
        if packet136:
            # Copy from the scalar decoder only while its callback owns the planes.
            # The UI still receives the checked CPU snapshot synchronously.
            packet=src/'ff10_ce.inc'
            text=packet.read_text()
            begin=text.index('static int ff10_copy(')
            end=text.index('int ff10_present_packet(',begin)
            patch(packet,[(text[begin:end],(build.ROOT/'tests/ff16.inc').read_text()+'\n')])
        build.ROOT = Path(root)
        build.VIDEO_API += ('LoadLibraryW','GetProcAddressW','FreeLibrary')
        sys.argv = [sys.argv[0],'--compiler',os.environ['GD13MY_HOME_CC'],
                    '--rom-exports',os.environ['GD13MY_HOME_EXPORTS'],
                    '--bearssl-source',str(deps/'bearssl-0.6'),'--h264-source',str(deps/'h264bsd'),
                    '--night-sensor','--audio-playback','--audio-capture','--aoa-manufacturer','Hyundai',
                    '--runtime-acceleration','--directdraw-output','--neon-bgra-opt-in',
                    '--field-accel-detail','--video-batch-read',str(destination/'isolated')]
        if mode=='stock21':
            sys.argv.insert(1,'--vid1-stock-stream')
        if mode=='recheck14':
            sys.argv.insert(1,'--ddraw-recheck')
        build.main(_stream23=mode=='stream23', _phone_header=_private[1] if _private else None)


if __name__ == '__main__':
    compile_test(*sys.argv[1:])
