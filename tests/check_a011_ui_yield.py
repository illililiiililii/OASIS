"""Measure a bounded first touch reply after an OEM timeout. Closed R12 ARM only."""
from functools import partial
from contextlib import nullcontext
import json
import sys
from unittest.mock import patch

import oasis_a011_receiver as driver
from check_a011_retry_timing import collect,reference,runner
from check_a011_pair import sizing12

CASES=((3,0),(3,1),(1,1),(3,4),(1,10))


def ready_frame(raw):
    """Probe completion only between IPC replies. Never split a packed reply."""
    if driver.digest(raw)!=sizing12()['sources'][driver.UNIT]:
        raise ValueError('only the R12 composition')
    entry=b'static int poll_touch_budget(void *opaque,int limited)'
    anchor=b'        if (limited && i && !pending) break;'
    if raw.count(entry)!=1 or raw.count(anchor)!=1:raise ValueError('ambiguous touch budget')
    # Only the projection owner consumes the done event and sends the ACK.
    # A drag may have acquired two coordinates with the same message.
    return raw.replace(entry,b'static int poll_worker(Projection *video);\n'+entry).replace(
        anchor,anchor+b"""
#if defined(I30_VIDEO_WORKER) && !defined(OASIS_FAIR144)
        if (i && !pending && video->worker.pending && video->external91 &&
            !video->busy_deadline && !video->output_preempted &&
            !video->goodbye_sent && !video->close_pending &&
            video->window && video->granted_focus==PROJECTED &&
            GetTickCount()-now>=20U && !local_exit_pending(video) &&
            i30_projection_surface()==video->window) {
            if (!poll_worker(video)) return 0;
            if (i30_projection_surface()!=video->window) return reset_pointer(video);
        }
#endif""")


def after_up(raw):
    if driver.digest(raw)!=sizing12()['sources'][driver.UNIT]:
        raise ValueError('only the R12 composition')
    loop=b'    uint32_t pending=0;'
    end=b'        if (!pending && video->external91 && video->busy_deadline) break;'
    if raw.count(loop)!=1 or raw.count(end)!=1:raise ValueError('ambiguous touch loop')
    # Preserve every read through the first UP, including timeout recovery.
    # Only the next contact can wait for the next normal polling period.
    return raw.replace(loop,b'''    const int recovering_drag=video->pointer_down && video->touch_timeouts;
'''+loop).replace(end,b'''        if (recovering_drag && !pending && !video->pointer_down &&
            action==I30_TOUCH_UP && !video->busy_deadline) {
            video->next_poll = GetTickCount() + 20U;
            break;
        }
'''+end)


def contact_boundary(raw):
    """Return to the receiver after the UP without moving the next input deadline."""
    timed=after_up(raw)
    delay=b'            video->next_poll = GetTickCount() + 20U;\n'
    if timed.count(delay)!=1:raise ValueError('ambiguous poll deadline')
    return timed.replace(delay,b'')


def change(raw):
    if driver.digest(raw)!=sizing12()['sources'][driver.UNIT]:
        raise ValueError('only the R12 composition')
    anchor=b'if (video->guide_read && video->touch_timeouts) limited=1;'
    if raw.count(anchor)!=1:raise ValueError('ambiguous recovery read')
    # Drain the full reply (including both points) after one failed IPC.
    # No second synchronous read this poll. No change to the owner queue.
    return raw.replace(anchor,b'if (video->touch_timeouts) limited=1;')


def run():
    modes={(): 'bounded', ('--cooldown',): 'cooldown', ('--remaining',): 'cooldown',
           ('--after-up',): 'up', ('--up-rest',): 'up', ('--ready-frame',): 'frame',
           ('--boundary',): 'boundary', ('--boundary-rest',): 'boundary'}
    key=tuple(sys.argv[1:])
    if not __debug__ or key not in modes:raise ValueError('fixed R12 stress inputs')
    mode=modes[key]
    baseline=reference('r10-retry-input')['session']
    assert reference('r12-guide-matrix')['matched']==len(baseline['cases'])==21
    matrix=CASES
    if key in (('--remaining',),('--up-rest',),('--boundary-rest',)):
        matrix=tuple((r['after'],r['refusals']) for r in baseline['cases']
                     if (r['after'],r['refusals']) not in CASES)
        assert len(set(matrix))==len(matrix)==16
    build=driver.observe_acquire
    def modify(raw):
        return {'up':after_up,'bounded':change,'frame':ready_frame,'boundary':contact_boundary}[mode](build(raw))
    with patch.object(driver,'observe_acquire',modify) if mode!='cooldown' else nullcontext():
        result=runner.verify(partial(collect,baseline=baseline,matrix=matrix,exact=False),
                             swipe=True,display_retry=True,retry_read=True,wave_open=True,version_return=True,
                             space_read=mode=='cooldown')
    assert not any(result[k] for k in ('physical','installed','release'))
    assert result['identity']=='temporary laboratory'
    unit=result['composition'][driver.UNIT]
    assert result['composition']==sizing12()['sources']|{driver.UNIT:unit}
    assert unit!=sizing12()['sources'][driver.UNIT]
    assert len(result['usb_cases'])==26 and result['controls']==10
    out=[]
    for case,row in zip(matrix,result['session']['cases'],strict=True):
        current=row['summary']
        old,=[r for r in baseline['cases'] if (r['after'],r['refusals'])==case]
        assert current['normal_playback_pass']==old['normal_playback_pass']==(case[1]!=99)
        for key in ('sha256','last_blit_age_ms','accepted_bytes','lost_sessions','accepted_session',
                    'touch_count','resets','reads','picture_order'):
            assert current[key]==old[key],(case,key,current[key],old[key])
        out.append(dict(case=case,changes={k:[v,current[k]] for k,v in old.items() if current[k]!=v},
                        frames=row['frames'][:7],reads=row['reads']))
    return dict(physical=False,installed=False,release=False,unit=unit,cases=out)


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
