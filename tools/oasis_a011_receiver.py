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


def returned_guide(raw):
    """Recheck the last guide buffer on an explicit focus release after the USB read."""
    if digest(raw)!='103f277fbc09375b3d748da22f7241aa1506f61a1b64959cafc0abfb8d47c411':
        raise ValueError('expected the complete R8 projection')
    raw=raw.replace(b'\r\n',b'\n')
    start=raw.index(b'static int drain_guide191(Projection *v)\n{')
    end=raw.index(b'    v->guide_stopped191 = 0;',start)
    checks=raw[start:end]
    if checks.count(b'return 1;')!=2 or checks.count(b'return ')!=2:
        raise ValueError('unexpected driver completion checks')
    # The normal pump and the focus path must agree about every submitted slot.
    raw=(raw[:start]+checks.replace(b'drain_guide191',b'guide_returnable191')
         .replace(b'return 1;',b'return 0;')+b'''    return 1;
}

static int drain_guide191(Projection *v)
{
    if (!guide_returnable191(v)) return 1;
'''+raw[end:])
    signature=b'static int audio_focus(Projection *video, const uint8_t *message, unsigned length)'
    for old,new in (
        (signature,b'#ifdef OASIS_PC_RESERVE205\nstatic int guide_returnable191(Projection *v);\n#endif\n\n'+signature),
        (b'''        video->playback && !video->audio_output &&
        !video->guide_stopped191 && !video->output_preempted &&''',
         b'''        video->playback && !video->output_preempted &&
        ((!video->audio_output && !video->guide_stopped191)
#ifdef OASIS_PC_RESERVE205
         /* The last DONE can arrive during the receive following the
          * pump. Inspect it before explicit release resets any headers.
          * Do not wait, keep a grant, or treat a reset as completion. */
         || (request==4U && video->guide_stopped191 && guide_returnable191(video))
#endif
        ) &&'''),
        (b'video->guide_handoff = idle_release ? GUIDE_RETURNED : GUIDE_NONE;',
         b'video->guide_handoff = idle_release && !video->close_pending ? GUIDE_RETURNED : GUIDE_NONE;')):
        if raw.count(old)!=1:
            raise ValueError('missing or ambiguous guide release')
        raw=raw.replace(old,new)
    return raw


def recover_input(raw):
    if digest(raw)!='8c7fbac872490342a302936a9aa3b6f0a3a14c5c975e4a0a6b7feddfc86b0cb2':
        raise ValueError('expected the verified release edge build')
    # In this fixed split build only, remember the pending guide *before*
    # pump_shared_audio clears its deadline on a successful write.
    for old,new in (
        (b'''    if (!media_barrier(video)) return 0;
#endif
    if (!pump_shared_audio(video))''',
         b'''    if (!media_barrier(video)) return 0;
#endif
    const int slow_guide_read = video->external91 && video->busy_deadline &&
        video->touch_timeouts && video->guidance_state==STREAMING &&
        video->audio_state!=STREAMING && video->audio_focused && video->audio_output;
    if (!pump_shared_audio(video))'''),
        (b'''            video->shared_audio_time+elapsed<video->busy_deadline &&
            video->busy_deadline-(video->shared_audio_time+elapsed)<=100U)''',
         b'''            video->shared_audio_time+elapsed<video->busy_deadline)'''),
        (b'''    return poll_touch(video);
}

static int control(''',
         b'''    /* A successful recovery should not immediately start a burst of
     * reads on the same window that timed out. Consume both MOVE points
     * already returned by the first call. Do not discard a pending UP. */
    return poll_touch_budget(video,slow_guide_read);
}

static int control(''')):
        if raw.count(old)!=1:raise ValueError('ambiguous poll branch')
        raw=raw.replace(old,new)
    if digest(raw)!='b6e1bf7a4aa724e02be0eeefa84f658504bab178164cd3076f889fe1470e1a77':
        raise ValueError('guide recovery composition changed')
    return raw


SWIPE='experiments/touch_swipe.h'
READER='experiments/touch_read.inc'
SWIPE_PIN='917b6854abe441e89e7e0e9ece66769fc67b15f4630e26eb1162ae154bb6f164'


def wide_moves(output,reader):
    """Negotiate larger MOVE deltas only for the private, matched R9 pair."""
    window=output[WINDOW].replace(b'\r\n',b'\n')
    reader=reader.replace(b'\r\n',b'\n')
    if digest(output[UNIT])!='b6e1bf7a4aa724e02be0eeefa84f658504bab178164cd3076f889fe1470e1a77' or \
       digest(window)!='aed6af38df9d95bfeb214b424e85a2552c9245f032c9a1674c86b55bffe4db59' or \
       digest(reader)!=PINS[READER]:
        raise ValueError('wide input requires R9')
    def change(raw,old,new):
        if raw.count(old)!=1:raise ValueError('unrecognized MOVE branch')
        return raw.replace(old,new)
    window=change(window,b'"experiments/touch_pair.h"',b'"experiments/touch_swipe.h"')
    window=change(window,b'&& detail == MOVE_PAIR_REQUEST &&',
                  b'&& (detail == MOVE_PAIR_REQUEST || detail == MOVE_SWIPE_REQUEST) &&')
    window=change(window,b'pair = pair_moves(sample,',b'pair = swipe_reply(detail, sample,')
    window=change(window,b'if (pair & MOVE_PAIR_TAG)',b'if (pair & (MOVE_PAIR_TAG | MOVE_SWIPE_TAG))')
    reader=change(reader,b'"touch_pair.h"',b'"touch_swipe.h"')
    reader=change(reader,b'MOVE_PAIR_REQUEST,0,100',b'MOVE_SWIPE_REQUEST,0,100')
    reader=change(reader,b'(*sample&MOVE_PAIR_TAG) && !unpack_moves',
                  b'(*sample&(MOVE_PAIR_TAG|MOVE_SWIPE_TAG)) && !unpack_swipe')
    output.update({WINDOW:window,READER:reader})


WAVE='ce_wave.c'
RETRY='experiments/guide_retry.inc'
RETRY_PINS={WAVE:'b2be52e0522d66a5220498fc2ec21b7eeeb9386a12f9a7d83b804e9c1dd4fade',
            RETRY:'91761dd70c4bb1b5c4da8a65802a23b8f39578e9201f71f3b87eb702ed5fa1d9'}


def guide_retry(output,wave):
    """Only the driver can issue the one-shot refusal, never a busy slot."""
    def change(raw,old,new):
        if raw.count(old)!=1:raise ValueError('ambiguous guide retry site')
        return raw.replace(old,new)
    wave=wave.replace(b'\r\n',b'\n')
    original=b'MMRESULT i30_playback_write(I30Playback *out, const BYTE *pcm, DWORD size)'
    attempt=b'MMRESULT i30_playback_attempt(I30Playback *out, const BYTE *pcm, DWORD size, unsigned *refusal)'
    wave=change(wave,original,attempt)
    write=b'    result = waveOutWrite(handle, header, sizeof(*header));'
    wave=change(wave,write,write+b'''
    if (refusal && result == WAVERR_STILLPLAYING && !*refusal) *refusal = 1U;
    if (refusal && result == MMSYSERR_NOERROR) *refusal = 0U;''')
    output[WAVE]=wave+b'\n'+original+b'\n{\n    return i30_playback_attempt(out,pcm,size,NULL);\n}\n'
    raw=output[UNIT]
    for old,new in (
        (b'    uint64_t shared_audio_due, busy_deadline;',
         b'    uint64_t shared_audio_due, busy_deadline;\n    unsigned guide_refusal;'),
        (b'            video->busy_deadline = 0;',
         b'            video->busy_deadline = 0;\n            video->guide_refusal = 0;'),
        (b'        video->audio_output = 0;',b'        video->audio_output = 0;\n        video->guide_refusal = 0;'),
        (b'    MMRESULT result = i30_playback_write(out, pcm, size);',
         b'    '+attempt+b';\n    MMRESULT result = i30_playback_attempt(out, pcm, size, &video->guide_refusal);'),
        (b'static int poll_projection(void *context)\n{',
         b'#include "experiments/guide_retry.inc"\nstatic int poll_projection(void *context)\n{'),
        (b'    if (!pump_shared_audio(video))\n        return 0;\n#ifdef OASIS_PC_IDLE191',
         b'    if (!pump_shared_audio(video) || !service_refused_guide(video))\n        return 0;\n#ifdef OASIS_PC_IDLE191')):
        raw=change(raw,old,new)
    output[UNIT]=raw


def display_rearm(output):
    # Keep R10's one-shot policy through the first picture. Once the
    # input window is active, a real refusal can arm the next poll.
    projection=output[UNIT]
    if digest(projection)!='485cf338e6b070e015d3ca16fe80f0f8ae08f5e982a2f72742cb30c60f7a10a6':
        raise ValueError('complete R10 projection required')
    old=b'    MMRESULT result = i30_playback_attempt(out, pcm, size, &video->guide_refusal);'
    if projection.count(old)!=1:raise ValueError('ambiguous output attempt')
    output[UNIT]=projection.replace(old,b'''    if (video->guide_refusal==2U && video->input_bound && video->input_picture)
        video->guide_refusal=0;
'''+old)
    if digest(output[UNIT])!='c5167f7e1a4c6262db346065fb7c810c1d45050df5a1ad17953da123aba8b20a':
        raise ValueError('unexpected display retry composition')


def recovery_read(output):
    """Defer additional IPC if the first read after a guide retry timed out."""
    raw=output[UNIT]
    if digest(raw)!='c5167f7e1a4c6262db346065fb7c810c1d45050df5a1ad17953da123aba8b20a':
        raise ValueError('display retry required')
    for before,after in (
        (b'    unsigned guide_refusal;',b'    unsigned guide_refusal, guide_read;'),
        (b'    if (video->guide_refusal==2U && video->input_bound && video->input_picture)',
         b'''    const int retry_read=video->guide_refusal==2U && video->input_bound &&
        video->input_picture && video->external91 && video->busy_deadline;
    if (video->guide_refusal==2U && video->input_bound && video->input_picture)'''),
        (b'    MMRESULT result = i30_playback_attempt(out, pcm, size, &video->guide_refusal);',
         b'''    MMRESULT result = i30_playback_attempt(out, pcm, size, &video->guide_refusal);
    if (retry_read && result==MMSYSERR_NOERROR) video->guide_read=1;'''),
        (b'        video->touch_timeouts = 0;\n        if (sample == I30_TOUCH_EMPTY)',
         b'''        /* A successful retry may have cleared busy_deadline just before
         * the timeout. Take the complete reply, including its paired MOVE.
         * Leave any further reads in the owner's queue for the next poll. */
        if (video->guide_read && video->touch_timeouts) limited=1;
        video->guide_read=0;
        video->touch_timeouts = 0;
        if (sample == I30_TOUCH_EMPTY)'''),
        (b'    video->touch_timeouts = 0;\n#ifdef OASIS_DEV48',
         b'    video->guide_read = 0;\n    video->touch_timeouts = 0;\n#ifdef OASIS_DEV48'),
        (b'            video->busy_deadline = 0;\n            video->guide_refusal = 0;',
         b'            video->busy_deadline = 0;\n            video->guide_read = video->guide_refusal = 0;'),
        (b'        video->audio_output = 0;\n        video->guide_refusal = 0;',
         b'        video->audio_output = 0;\n        video->guide_read = video->guide_refusal = 0;')):
        if raw.count(before)!=1:raise ValueError('ambiguous retry read site')
        raw=raw.replace(before,after)
    if digest(raw)!='cec42b6b829d1500dc91daccef93a6b2fe96fda4818414ae5ab55d041af05448':
        raise ValueError('unexpected recovery read composition')
    output[UNIT]=raw


CLIENT='ce_aa_usb_client.c'
CLIENT_PIN='63323a632d63a3fa8442828adb661918eb0972a39d3650831c2bfe8df3e5f9b7'
ACQUIRE='experiments/route_acquire.h'
ACQUIRE_PIN='2c0da1bc18be212bbcc931d9970d4842c940c5f88304120e55abbf0da9461f3b'


def observe_acquire(raw):
    """Hide a transient free indication at each of the four R11 device opens."""
    if digest(raw)!='cec42b6b829d1500dc91daccef93a6b2fe96fda4818414ae5ab55d041af05448':
        raise ValueError('requires R11 projection')
    marker=b'/* Observation only. The ordinary product mixer'
    if raw.count(marker)!=1:
        raise ValueError('missing route declarations')
    raw=raw.replace(marker,b'#include "experiments/route_acquire.h"\n'+marker)
    for var,depth,split,guarded in ((b'video',12,True,True),(b'v',4,False,True),
                                    (b'video',16,False,True),(b'video',16,True,False)):
        indent=b' '*depth
        assign=indent+var+b'->audio_output = '
        call=assign+b'i30_playback_acquire();\n'
        if split:
            call=(b'#ifdef OASIS_PC_RESERVE205\n'+assign+
                  b'video->external91 ? i30_playback_acquire_guide() : i30_playback_acquire();\n'
                  b'#else\n'+call+b'#endif\n')
        lease=indent+b'wave_lease77('+var+b');\n'
        if guarded:
            lease=b'#ifdef OASIS_ROUTE77\n'+lease+b'#endif\n'
        if raw.count(call+lease)!=1:
            raise ValueError('missing or ambiguous device open')
        route=b'video->external91' if split else b'0'
        raw=raw.replace(call+lease,indent+b'acquire_route('+var+b', '+route+b');\n')
    if b'i30_playback_acquire' in raw or raw.count(b'acquire_route(')!=4:
        raise ValueError('incomplete open coverage')
    return raw


SPACED_PROJECTION='9c12da571f0f41a15f34f34e79892ee38bd084dcc51355a6ee24e507c13ac2dc'


CONTACT_PROJECTION='add17ec9a3ffe256cc5cfd0d80ca717679ae8fd4b877c2e5afd24bfa1e1dbfb1'


def return_after_contact(raw):
    """Give receive a turn after recovering UP. Do not rearm next_poll or split replies."""
    if digest(raw)!='68674c5957cd251906c8202ea373b271119b99ebb7276758c374d5885989e36c':
        raise ValueError('complete R12 projection required')
    loop=b'    uint32_t pending=0;'
    end=b'        if (!pending && video->external91 && video->busy_deadline) break;'
    if raw.count(loop)!=1 or raw.count(end)!=1:raise ValueError('ambiguous touch recovery')
    result=raw.replace(loop,b'''    const int recovering_drag=video->pointer_down && video->touch_timeouts;
'''+loop).replace(end,b'''        if (recovering_drag && !pending && !video->pointer_down &&
            action==I30_TOUCH_UP && !video->busy_deadline) {
            break;
        }
'''+end)
    if digest(result)!=CONTACT_PROJECTION:raise ValueError('unexpected recovery boundary')
    return result


def space_failed_read(raw):
    """Keep the normal poll interval after a stalled OEM window call."""
    if digest(raw)!='68674c5957cd251906c8202ea373b271119b99ebb7276758c374d5885989e36c':
        raise ValueError('complete R12 projection required')
    anchor=b'            if (++video->touch_timeouts == 3 || i30_projection_surface() != video->window)'
    if raw.count(anchor)!=1:raise ValueError('ambiguous read failure')
    # A read can take longer than the entire 20 ms interval. Leave the
    # next queued sample with its owner while AA services audio and video.
    # Do not sleep or defer the existing busy guide recovery path.
    result=raw.replace(anchor,b'''            if (!video->busy_deadline)
                video->next_poll = GetTickCount() + 20U;
'''+anchor)
    if digest(result)!=SPACED_PROJECTION:raise ValueError('unexpected touch composition')
    return result


DRAINED_FILE='experiments/drained_media.inc'
DRAINED_PIN='05fcf4f9f225c91a6c9d447766ed17f7751a8a09ccac8cf24349faebf44e00d1'
DRAINED_PROJECTION='dd202ca76532ad65485b0552fa03ea54684b55fc0621b502ae5cb0d3f7fb507a'


def drained_head(raw,body):
    """Offer one complete media block when restarting an empty, returned ring."""
    if digest(raw)!='68674c5957cd251906c8202ea373b271119b99ebb7276758c374d5885989e36c' or digest(body)!=DRAINED_PIN:
        raise ValueError('unexpected media composition')
    old=b'first_guide191(video,channels) ? now : now + SHARED_AUDIO_PERIOD_MS;'
    at=b'static int first_guide191('
    if raw.count(old)!=1 or raw.count(at)!=1:raise ValueError('ambiguous due site')
    # Do not advance any active cadence or move an existing retry deadline.
    result=raw.replace(at,body+b'\n'+at).replace(old,
        b'(first_guide191(video,channels) || drained_media(video,channels)) ? now : now + SHARED_AUDIO_PERIOD_MS;')
    if digest(result)!=DRAINED_PROJECTION:raise ValueError('unexpected media result')
    return result


QUEUE='experiments/ce_pcm_queue.h'
FULL_MIX='experiments/pcm_full.inc'
MIX_PINS={QUEUE:'408835b22f3d55b320185ffbb5815eeebfcb20988778ddfc54420353c84326b3',
          FULL_MIX:'4a87d2414f3e81d7c72b165d8b7ef4c7b7da43fb0a34b12b58769d1aa7147450'}
MIX_COMPOSED='9d7c14324a33d8f40cc987f9982f86338c109990768126b40abbaf7506e92bae'


def complete_blocks(queue,body):
    if digest(queue)!=MIX_PINS[QUEUE] or digest(body)!=MIX_PINS[FULL_MIX]:
        raise ValueError('unexpected mixer input')
    anchor=b'    if (!borrowed) {'
    if queue.count(anchor)!=1:raise ValueError('ambiguous mixed output')
    result=queue.replace(anchor,body+anchor)
    if digest(result)!=MIX_COMPOSED:raise ValueError('unexpected mixer composition')
    return result


VERSION_EVENT='experiments/version_event.inc'
VERSION_EVENT_PIN='c1299d4e5dccf6b1e058eaee54b7635b797a31a39688e24830d6efa644f997c6'
GUARDED_VERSION='fe93be282e7b3f41fa5a19bea05c48532d51cdfd899439d604aecceb5196b0a9'


def version_event_guard(client,body):
    if digest(client)!='4d0f2bebd05a19195c1fc4553965a7d58f0573e0507f79701ea53d88ecfaa860' or digest(body)!=VERSION_EVENT_PIN:
        raise ValueError('expected the R12 listener and fixed handoff')
    old=b'                signal_status(I30_AA_VERSION);\n                link->start = GetTickCount();\n'
    if client.count(old)!=1:raise ValueError('ambiguous version event')
    result=client.replace(old,body)
    if digest(result)!=GUARDED_VERSION:raise ValueError('unexpected version handoff')
    return result


SWITCH_EVENT='experiments/switch_event.inc'
SWITCH_EVENT_PIN='e4b581051d8a34df5ac67b6b3776f36039762d6a9d7a5f62df4f29d6466e442c'
GUARDED_SWITCH='320e025f2aee75cfdd2f3c7b187957cfca13e107da83986314afd8ae44c3fe04'


def switch_event_guard(client,body):
    if digest(client)!=GUARDED_VERSION or digest(body)!=SWITCH_EVENT_PIN:
        raise ValueError('switch event requires unchanged R13 and pinned ARM source')
    old=b'    if (!transfer_allowed(link))\n        return 0;\n#ifdef OASIS_SETUP86\n'
    progress=b'    /* Tell the menu before issuing START: the phone can disconnect during the transfer. */\n    signal_status(I30_AA_SWITCH);\n'
    if client.count(old)!=1 or client.count(progress)!=1:raise ValueError('ambiguous START event')
    result=client.replace(old,body+b'#ifdef OASIS_SETUP86\n').replace(progress,b'')
    if digest(result)!=GUARDED_SWITCH:raise ValueError('unexpected switch handoff')
    return result


DRAIN_EVENT='experiments/attach_failure.inc'
DRAIN_EVENT_PIN='7d6d7613ab58c7e371e42b731e622f3c0fcd60c0288b6ecb82d076e8f3db3ef7'
DRAINED_ATTACH='1cb5c9f886e6bb21d92c2b30df82e04c1c274f688b9f3db672bf402571b4e1c3'


def drain_guard(client,body):
    if digest(client)!=GUARDED_SWITCH or digest(body)!=DRAIN_EVENT_PIN:
        raise ValueError('require pinned START source and listener drain')
    client=client.replace(b'\r\n',b'\n')
    decl=b'static int no_storage(const UsbDevice *info)'
    start=b'        if (data) {\n#ifdef OASIS_SINGLE_ATTACH27'
    if client.count(decl)!=1 or client.count(start)!=1:raise ValueError('ambiguous accessory entry')
    result=client.replace(decl,body+b'\n'+decl).replace(start,
        b'        if (data && prior_result_consumed(&link)) {\n#ifdef OASIS_SINGLE_ATTACH27')
    if digest(result)!=DRAINED_ATTACH:raise ValueError('unexpected listener drain')
    return result


OWNED_ATTACH='fc58835027f6886cea752400a051a69d2accac29c4fef27b263642c25ee5a8ac'

def owned_guard(client):
    """Candidate only. Acquire before waiting and hold through the terminal notification."""
    if digest(client)!=DRAINED_ATTACH:raise ValueError('owner requires known drain source')
    check=b'        if (data && prior_result_consumed(&link)) {\n#ifdef OASIS_SINGLE_ATTACH27'
    before=b'#endif\n#ifdef I30_FIELD_DIAGNOSTICS\n            i30_field_open(&link.diag);'
    if client.count(check)!=1 or client.count(before)!=1:raise ValueError('ambiguous owner boundary')
    code=client.replace(check,b'        if (data) {\n#ifdef OASIS_SINGLE_ATTACH27')
    code=code.replace(before,b'''            if (!prior_result_consumed(&link)) {
                CloseHandle(owner);
                CloseHandle(link.stop);
                return 0;
            }
'''+before)
    result=b'#define OASIS_SINGLE_ATTACH27 1\n'+code
    if digest(result)!=OWNED_ATTACH:raise ValueError('unexpected owner composition')
    return result


def prepare(work,*,r8=False,r9=False,swipe=False,retry=False,display_retry=False,retry_read=False,wave_open=False,version_return=False,space_read=False,media_head=False,contact_return=False,full_mix=False,version_event=False,switch_event=False,drain_event=False,owned=False):
    """Validate every input before editing any file. Never edit the repository."""
    if (not __debug__ or not work.name.startswith('receiver188-') or
            work.resolve(strict=True)!=work or work.is_relative_to(ROOT)):
        raise ValueError('private PC receiver required')
    if owned and not drain_event:raise ValueError('owner requires drain')
    if drain_event and not switch_event:raise ValueError('drain requires START guard')
    if switch_event and not version_event:raise ValueError("switch event requires R13")
    if version_event and (not version_return or contact_return or space_read or media_head or full_mix):
        raise ValueError('version event requires standalone R12')
    if full_mix and (not version_return or contact_return or space_read or media_head):
        raise ValueError('mix requires standalone R12')
    if contact_return and (not version_return or space_read or media_head):
        raise ValueError('contact return requires standalone R12')
    if media_head and (not version_return or space_read):raise ValueError('media head requires unchanged R12 timing')
    if space_read and not version_return:raise ValueError('spacing requires R12')
    if version_return and not wave_open:raise ValueError('version return requires observed opens')
    if wave_open and not retry_read:raise ValueError('open observation requires R11')
    if retry_read and not display_retry:raise ValueError('retry read requires display retry')
    if display_retry and not (retry and swipe):raise ValueError('display retry requires complete R10')
    if retry and not r9:raise ValueError('guide retry requires R9')
    if swipe and not r9:
        raise ValueError('wide input requires R9')
    if r9 and not r8:
        raise ValueError('R9 requires the complete R8 composition')
    dst=work/'src/ce'
    source=ROOT/'src/ce'
    data={}
    pins=PINS|{SWIPE:SWIPE_PIN} if swipe else PINS
    if retry:pins=pins|RETRY_PINS
    if wave_open:pins=pins|{ACQUIRE:ACQUIRE_PIN}
    if version_return:pins=pins|{CLIENT:CLIENT_PIN}
    if version_event:pins=pins|{VERSION_EVENT:VERSION_EVENT_PIN}
    if switch_event:pins=pins|{SWITCH_EVENT:SWITCH_EVENT_PIN}
    if drain_event:pins=pins|{DRAIN_EVENT:DRAIN_EVENT_PIN}
    if full_mix:pins=pins|MIX_PINS
    if media_head:pins=pins|{DRAINED_FILE:DRAINED_PIN}
    for name,pin in pins.items():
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
    if r9:
        output[UNIT]=recover_input(returned_guide(output[UNIT]))
    if swipe:
        wide_moves(output,data[READER])
    if retry:guide_retry(output,data[WAVE])
    if display_retry:display_rearm(output)
    if retry_read:recovery_read(output)
    if wave_open:output[UNIT]=observe_acquire(output[UNIT])
    if full_mix:output[QUEUE]=complete_blocks(data[QUEUE],data[FULL_MIX])
    if contact_return:output[UNIT]=return_after_contact(output[UNIT])
    if media_head:output[UNIT]=drained_head(output[UNIT],data[DRAINED_FILE])
    if space_read:output[UNIT]=space_failed_read(output[UNIT])
    if version_return:output[CLIENT]=b'#define OASIS_VERSION_RETURN 1\n'+data[CLIENT]
    if version_event:output[CLIENT]=version_event_guard(output[CLIENT],data[VERSION_EVENT])
    if switch_event:output[CLIENT]=switch_event_guard(output[CLIENT],data[SWITCH_EVENT])
    if drain_event:output[CLIENT]=drain_guard(output[CLIENT],data[DRAIN_EVENT])
    if owned:output[CLIENT]=owned_guard(output[CLIENT])
    for name,raw in output.items():
        (dst/name).write_bytes(raw)
        if (dst/name).read_bytes()!=raw:
            raise OSError('private CE source reread failed')
    result={name:digest(raw) for name,raw in output.items()}
    if retry:result[RETRY]=RETRY_PINS[RETRY]
    if swipe:result[SWIPE]=SWIPE_PIN
    if wave_open:result[ACQUIRE]=ACQUIRE_PIN
    return result
