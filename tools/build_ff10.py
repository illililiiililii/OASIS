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


def compile_test(mode):
    if not __debug__ or mode not in ('planar','packed','mic','single','control14','recheck14','pause14','lower14') or OUT.resolve()!=OUT or (OUT/mode).exists() and any((OUT/mode).iterdir()):
        raise ValueError('Choose a fresh, local experiment')
    deps = WORK/'work/renew-26-rear-nav-check/dependencies'
    with TemporaryDirectory() as root:
        src = Path(root)/'src/ce'
        shutil.copytree(build.ROOT/'src/ce',src)
        shutil.copy(build.ROOT/'tests/ff10_ce.inc',src)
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
        patch(src/'ce_aa_video.c',[
            ('struct I30Video {','static void ff10_stop(I30Video *);\nstruct I30Video {\n'
             '    uint8_t *ff10_data;\n    unsigned ff10, ff10_header, ff10_shown;'),
            ('video->picture = 0;', '''video->picture = 0;
    video->ff10 = acceleration == I30_ACCEL_DDRAW;
    video->ff10_data = 0;
    video->ff10_header = video->ff10_shown = 0;'''),
            ('IsProcessorFeaturePresent(I30_PF_ARM_NEON) ?', '0 ?'),
            ('video->dsp_requested = acceleration == I30_ACCEL_DSP;', 'video->dsp_requested = 0;'),
            ('i30_dsp_video_close(video->dsp);','ff10_stop(video);\n        i30_dsp_video_close(video->dsp);'),
            ('typedef struct DspOutput {',('#define FF10_PACKED 1\n' if mode=='packed' else '')+
             '#include "ff10_ce.inc"\ntypedef struct DspOutput {'),
            ('return decode_software(out->video,','return ff10_decode(out->video,')])
        patch(src/'ce_aa_native_display.cpp',[
            ('state->ddraw_neon = IsProcessorFeaturePresent(I30_PF_ARM_NEON) != 0;', 'state->ddraw_neon = false;')])
        tag = 'I30_DDRAW_UYVY_TAG' if mode=='packed' else 'I30_DDRAW_FRAME_TAG'
        patch(src/'ce_aa_projection.c',[
            ('static int present_ddraw(','extern int ff10_present_packet(uint8_t *, unsigned);\nstatic int present_ddraw('),
            ('__builtin_memcpy(video->ddraw_frame + sizeof(*geometry), pixels, size);',
             '''if (pixels)
        __builtin_memcpy(video->ddraw_frame + sizeof(*geometry), pixels, size);
    else if (tag != TRIAL_TAG ||
             !ff10_present_packet(video->ddraw_frame + sizeof(*geometry), size))
        return 0;'''.replace('TRIAL_TAG',tag))])
        build.ROOT = Path(root)
        build.VIDEO_API += ('LoadLibraryW','GetProcAddressW','FreeLibrary')
        sys.argv = [sys.argv[0],'--compiler',os.environ['GD13MY_HOME_CC'],
                    '--rom-exports',os.environ['GD13MY_HOME_EXPORTS'],
                    '--bearssl-source',str(deps/'bearssl-0.6'),'--h264-source',str(deps/'h264bsd'),
                    '--night-sensor','--audio-playback','--audio-capture','--aoa-manufacturer','Hyundai',
                    '--runtime-acceleration','--directdraw-output','--neon-bgra-opt-in',
                    '--field-accel-detail','--video-batch-read',str(OUT/mode/'isolated')]
        if mode=='recheck14':
            sys.argv.insert(1,'--ddraw-recheck')
        build.main()


if __name__ == '__main__':
    compile_test(*sys.argv[1:])
