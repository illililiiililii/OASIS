"""Compose the verified A011 input/display changes in an isolated CE source tree."""
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
UNIT='ce_aa_projection.c'
WINDOW='ce_aa_native_display.cpp'
VIDEO='ce_aa_video.c'
PINS={
    UNIT:'989ca09645271748627276b3fedd2bfcfa602f1a9fac450cf398eb38640d4595',
    VIDEO:'6d3dfd7c39dd5c5569fc44a3ccad2331ba791d5a3df536d7e30f3ecb05b7a7cc',
    WINDOW:'6985eefadb53495f2ff7924af1180097016a8ca06284828bcb10f012bc9c53aa',
    'experiments/touch_pair.h':'d8c6e967da3610a00795d19da4091749c5a7f3e2529690be1c9264ed4d330ab6',
    'experiments/touch_read.inc':'0541e3d8a72da04c64efeb1df33e77194a22d235feaf228e4672e3396eb50d85',
}


def digest(raw):
    return sha256(raw.replace(b'\r\n',b'\n')).hexdigest()


def paired(raw):
    """Keep the four-report limit, even when the last window call delivered two."""
    raw=raw.replace(b'\r\n',b'\n')
    if digest(raw)!=PINS[UNIT]:
        raise ValueError('unrecognized A011 projection input')
    before=b'    for (unsigned i = 0; i < 4; ++i) {\n        if (!touch_window(video, I30_TOUCH_READ, &sample)) {'
    for old,new in (
        (b'static int poll_touch(void *opaque)\n{',
         b'#include "experiments/touch_read.inc"\nstatic int poll_touch(void *opaque)\n{'),
        (before,b'    uint32_t pending=0;\n    for (unsigned i = 0; i < 4; ++i) {\n        if (!read_moves(video,i,&sample,&pending)) {'),
        (b'if (video->external91 && video->busy_deadline) break;',
         b'if (!pending && video->external91 && video->busy_deadline) break;')):
        if raw.count(old)!=1:
            raise ValueError('missing or ambiguous touch loop')
        raw=raw.replace(old,new)
    return raw


def last_window(raw):
    """R8. Account for display work before a blocking input call, on refusal only."""
    for old,new in (
        (b'static int poll_touch(void *opaque)\n{',
         b'static int poll_touch_budget(void *opaque,int limited)\n{'),
        (b'        if (!read_moves(video,i,&sample,&pending)) {',
         b'        if (limited && i && !pending) break;\n        if (!read_moves(video,i,&sample,&pending)) {'),
        (b'static int input_message(Projection *video,',
         b'static int poll_touch(void *opaque) { return poll_touch_budget(opaque,0); }\n\nstatic int input_message(Projection *video,'),
        (b'    return offer_stock_focus(video) && poll_touch(video);',
         b'''    if (!offer_stock_focus(video)) return 0;
    /* Private comparison: did display work consume a real period
     * after the usual pump? Do not wait for a synchronous input read. */
    if (video->external91 && video->busy_deadline && video->input_bound &&
        video->audio_focused && video->audio_output && video->shared_audio &&
        video->guidance_state==STREAMING && video->audio_state!=STREAMING &&
        !video->close_pending && !video->goodbye_sent && !video->output_preempted &&
        video->window && video->granted_focus==PROJECTED) {
        const uint32_t elapsed=GetTickCount()-video->shared_audio_tick;
        if (elapsed>=SHARED_AUDIO_PERIOD_MS &&
            video->shared_audio_time+elapsed<video->busy_deadline &&
            video->busy_deadline-(video->shared_audio_time+elapsed)<=100U) {
            if (!yield_preempted_audio(video)) return 0;
            if (video->audio_focused && video->audio_output && video->busy_deadline &&
                i30_projection_surface()==video->window && !pump_shared_audio(video))
                return 0;
            return poll_touch_budget(video,1);
        }
    }
    return poll_touch(video);''')):
        if raw.count(old)!=1:
            raise ValueError('missing or ambiguous R8 pump')
        raw=raw.replace(old,new)
    return raw


def prepare(work,*,r8=False):
    """Validate every input before editing any file. Never edit the repository."""
    if (not __debug__ or not work.name.startswith('receiver188-') or
            work.resolve(strict=True)!=work or work.is_relative_to(ROOT)):
        raise ValueError('private PC receiver required')
    dst=work/'src/ce'
    source=ROOT/'src/ce'
    data={}
    for name,pin in PINS.items():
        path=dst/name
        if (path.resolve(strict=True)!=path or path.stat().st_nlink!=1 or
                path.samefile(source/name)):
            raise ValueError('private unlinked CE sources required')
        data[name]=path.read_bytes()
        if data[name]!=(source/name).read_bytes() or digest(data[name])!=pin:
            raise ValueError('modified CE source '+name)
    output={UNIT:paired(data[UNIT]),WINDOW:b'#define OASIS_MOVE_PAIR 1\n'+data[WINDOW],
            VIDEO:b'#define OASIS_RECHECK_565 1\n'+data[VIDEO]}
    if r8:
        output[UNIT]=last_window(output[UNIT])
    for name,raw in output.items():
        (dst/name).write_bytes(raw)
        if (dst/name).read_bytes()!=raw:
            raise OSError('private CE source reread failed')
    return {name:digest(raw) for name,raw in output.items()}
