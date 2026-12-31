"""Test pump placement around touch IPC against frozen, unchanged 250ms deadline controls."""
from hashlib import sha256
import json
import sys
from unittest.mock import patch
import check_a011_deadline as trial


def place_pump(build,*,before=False,limited=False,last_window=False):
    def wrap(*args,**kwargs):
        root=trial.ce.ROOT
        file=root/trial.UNIT
        if (root==trial.ROOT or not root.name.startswith('receiver188-') or
                file.resolve(strict=True)!=file or file.stat().st_nlink!=1 or
                file.samefile(trial.ROOT/trial.UNIT)):
            raise ValueError('fresh private receiver required')
        raw=file.read_bytes()
        old=b'    return offer_stock_focus(video) && poll_touch(video);'
        assert raw.count(old)==1
        branch=b'#include "experiments/prompt_after_touch.inc"'
        if before:
            branch=b'''    /* Private comparison: did display work consume a real period
     * after the usual pump? Do not wait for a synchronous input read. */
    if (video->external91 && video->busy_deadline && video->input_bound &&
        video->audio_focused && video->audio_output && video->shared_audio &&
        video->guidance_state==STREAMING && video->audio_state!=STREAMING &&
        !video->close_pending && !video->goodbye_sent && !video->output_preempted &&
        video->window && video->granted_focus==PROJECTED) {
        const uint32_t elapsed=GetTickCount()-video->shared_audio_tick;
        if (elapsed>=SHARED_AUDIO_PERIOD_MS &&
            video->shared_audio_time+elapsed<video->busy_deadline) {
            if (!yield_preempted_audio(video)) return 0;
            if (video->audio_focused && video->audio_output && video->busy_deadline &&
                i30_projection_surface()==video->window && !pump_shared_audio(video))
                return 0;
        }
    }
    return poll_touch(video);'''
        if last_window:
            assert before and limited
            # Keep the ordinary input cadence until the *next* synchronous
            # window call could consume everything left of the original lease.
            # Neither change the timeout nor advance a virtual clock.
            key=b'video->shared_audio_time+elapsed<video->busy_deadline)'
            assert branch.count(key)==1
            branch=branch.replace(key,b'''video->shared_audio_time+elapsed<video->busy_deadline &&
            video->busy_deadline-(video->shared_audio_time+elapsed)<=100U)''')
        if limited:
            assert before
            # A successful retry clears busy_deadline. Keep that same poll
            # under the original one-window-call budget, including RESET.
            for find,replace in (
                (b'static int poll_touch(void *opaque)\n{',
                 b'static int poll_touch_budget(void *opaque,int limited)\n{'),
                (b'        if (!read_moves(video,i,&sample,&pending)) {',
                 b'        if (limited && i && !pending) break;\n        if (!read_moves(video,i,&sample,&pending)) {'),
                (b'static int input_message(Projection *video,',
                 b'static int poll_touch(void *opaque) { return poll_touch_budget(opaque,0); }\n\nstatic int input_message(Projection *video,')):
                assert raw.count(find)==1
                raw=raw.replace(find,replace)
            find=b'                return 0;\n        }\n    }\n    return poll_touch(video);'
            assert branch.count(find)==1
            branch=branch.replace(find,b'                return 0;\n            return poll_touch_budget(video,1);\n        }\n    }\n    return poll_touch(video);')
        file.write_bytes(raw.replace(old,b'    if (!offer_stock_focus(video)) return 0;\n'+branch))
        return build(*args,**kwargs)
    return wrap


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--before'],['--limited'],['--last-window']):raise ValueError('use saved controls only')
    ref=trial.base.reference('r6-audio-deadline')
    packets=tuple(trial.audio.emu.stress_frames(30,180,motion=True))
    digest=sha256()
    for data,_ in packets:
        digest.update(len(data).to_bytes(4,'little'))
        digest.update(data)
    assert digest.hexdigest()==ref['input_hash']
    last_window='--last-window' in sys.argv
    with patch.object(trial,'reserve',lambda build:place_pump(build,before=bool(sys.argv[1:]),
            limited=last_window or '--limited' in sys.argv,last_window=last_window)):
        after=trial.run(True,packets)
    baseline=ref['before']['cases']
    for a,b in zip(baseline,after['cases'],strict=True):
        for key in ('after','refusals','picture_order','video_ack','blit_count','touch_count',
                    'acknowledgements','resources_released','last_blit_gap_ms'):
            assert a[key]==b[key],key
        if b['original_complete']:
            assert b['sha256']==baseline[0]['sha256'] and b['accepted_bytes']==12288
        if a['original_complete']:assert b['original_complete']
    print(json.dumps(dict(physical=False,installed=False,clock=ref['clock'],output=ref['output'],
                          input_hash=ref['input_hash'],**after),indent=2,allow_nan=False))
