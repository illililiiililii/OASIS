"""Build temporary diagnostic-only DSP PE with per-start-operation timings."""
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import build_ce_usb as build
from build_ce_ffmpeg_trial import patch

repo=Path(__file__).resolve().parents[1]
work=Path('D:/GD13MY-Dev-Interim/Workspace')
deps=work/'work/renew-26-rear-nav-check/dependencies'
out=work/'terra14-dspdetail'/'isolated'
if out.parent.exists():
    raise ValueError('Expected fresh output')
out.parent.mkdir()
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    source=root/'src/ce'
    shutil.copytree(repo/'src/ce',source)
    path=source/'experiments/ce_dsp_video.c'
    patch(path,[
        ('''    SetLastError(0);
    CE_HANDLE claim = CreateEventW(0, 1, 0, L"i30.GD13MY.VID1.Experimental");
    if (!claim)
        return 0;
    if (GetLastError() == ALREADY_EXISTS) {''',
         '''    SetLastError(0);
    uint32_t detail_tick = GetTickCount();
    CE_HANDLE claim = CreateEventW(0, 1, 0, L"i30.GD13MY.VID1.Experimental");
    uint32_t claim_error = GetLastError();
    i30_field_event(video->diag, "dsp_detail_claim_ms_ok", GetTickCount() - detail_tick, claim != 0);
    if (!claim)
        return 0;
    if (claim_error == ALREADY_EXISTS) {'''),
        ('''    CE_HANDLE device = CreateFileW(L"VID1:", 0, 0, 0, 3, 0, 0);
    if (!device || device == (CE_HANDLE)(uintptr_t)-1)
        return 0;''',
         '''    detail_tick = GetTickCount();
    CE_HANDLE device = CreateFileW(L"VID1:", 0, 0, 0, 3, 0, 0);
    i30_field_event(video->diag, "dsp_detail_open_ms_ok", GetTickCount() - detail_tick,
                    device && device != (CE_HANDLE)(uintptr_t)-1);
    if (!device || device == (CE_HANDLE)(uintptr_t)-1)
        return 0;'''),
        ('''    if (!allocate_memory(video, &video->input, INPUT_CAPACITY) ||
        !allocate_memory(video, &video->output, w * h * 2U))
        return 0;''',
         '''    detail_tick = GetTickCount();
    int input_ok = allocate_memory(video, &video->input, INPUT_CAPACITY);
    i30_field_event(video->diag, "dsp_detail_input_ms_ok", GetTickCount() - detail_tick, input_ok);
    if (!input_ok)
        return 0;
    detail_tick = GetTickCount();
    int output_ok = allocate_memory(video, &video->output, w * h * 2U);
    i30_field_event(video->diag, "dsp_detail_output_ms_ok", GetTickCount() - detail_tick, output_ok);
    if (!output_ok)
        return 0;'''),
        ('''    if (!ioctl_call(video, VID_INIT, request, sizeof(*request), &status) ||
        status || !request->slot || request->slot > 16U || request->other_slot) {''',
         '''    detail_tick = GetTickCount();
    int init_ok = ioctl_call(video, VID_INIT, request, sizeof(*request), &status);
    i30_field_event(video->diag, "dsp_detail_init_ms_ok", GetTickCount() - detail_tick, init_ok);
    if (!init_ok || status || !request->slot || request->slot > 16U || request->other_slot) {''')])
    build.ROOT=root
    sys.argv=[sys.argv[0],'--compiler',os.environ['GD13MY_HOME_CC'],
              '--rom-exports',os.environ['GD13MY_HOME_EXPORTS'],
              '--bearssl-source',str(deps/'bearssl-0.6'),'--h264-source',str(deps/'h264bsd'),
              '--night-sensor','--audio-playback','--audio-capture','--aoa-manufacturer','Hyundai',
              '--runtime-acceleration','--directdraw-output','--neon-bgra-opt-in',
              '--field-accel-detail','--pipeline-trace','--video-batch-read',
              '--video-decoder','dsp',str(out)]
    build.main()
