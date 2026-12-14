"""Build an isolated FF10 planar PE with or without the buffered trace."""
from pathlib import Path
import sys
import build_ff10

mode = sys.argv[1]
if mode not in ('trace', 'control'):
    raise ValueError('Expected trace or control')
build_ff10.OUT = Path('D:/GD13MY-Dev-Interim/Workspace/terra14-' + ('trace-detailed' if mode == 'trace' else mode))
build_ff10.OUT.mkdir(exist_ok=True)
original = build_ff10.build.main

def with_trace():
    sys.argv.insert(-1, '--pipeline-trace')
    original()

if mode == 'trace':
    original_patch = build_ff10.patch
    def traced_patch(path, pairs):
        if path.name == 'ce_aa_video.c':
            src = path.parent
            original_patch(src/'ce_aa_field_diag.h', [
                ('TRACE_FALLBACK_BEGIN, TRACE_FALLBACK_END };',
                 'TRACE_FALLBACK_BEGIN, TRACE_FALLBACK_END, TRACE_DECODE_COST, TRACE_COPY_COST, TRACE_SEND_COST };')])
            original_patch(src/'ce_aa_field_diag.c', [
                ('"trace_dsp_decode_end", "trace_fallback_begin", "trace_fallback_end"};',
                 '"trace_dsp_decode_end", "trace_fallback_begin", "trace_fallback_end", '
                 '"trace_decode_cost", "trace_copy_cost", "trace_send_cost"};')])
            original_patch(src/'ce_aa_projection.c', [
                ('    uint32_t frame_started = i30_field_decode_start(video->diag);',
                 '''    uint32_t frame_started = i30_field_decode_start(video->diag);
#if defined(I30_PIPELINE_TRACE) && !defined(I30_VIDEO_WORKER)
    uint32_t before_decode = video->diag ? video->diag->decode_ms : 0;
    uint32_t before_copy = video->diag ? video->diag->stages.dd_copy_ms : 0;
    uint32_t before_send = video->diag ? video->diag->stages.dd_send_ms : 0;
#endif'''),
                ('    if (rendered > 0 && video->diag && video->diag->file) {',
                 '''#if defined(I30_PIPELINE_TRACE) && !defined(I30_VIDEO_WORKER)
    if (video->diag) {
        i30_trace_add(video->diag, TRACE_DECODE_COST, video->trace_id, video->diag->decode_ms - before_decode);
        i30_trace_add(video->diag, TRACE_COPY_COST, video->trace_id, video->diag->stages.dd_copy_ms - before_copy);
        i30_trace_add(video->diag, TRACE_SEND_COST, video->trace_id, video->diag->stages.dd_send_ms - before_send);
    }
#endif
    if (rendered > 0 && video->diag && video->diag->file) {''')])
        original_patch(path, pairs)
    build_ff10.patch = traced_patch
    build_ff10.build.main = with_trace
build_ff10.compile_test('planar')
