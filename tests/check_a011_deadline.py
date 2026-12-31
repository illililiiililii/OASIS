"""Measure the last 100ms of the existing 250ms output budget. No deadline changes."""
from functools import partial
from hashlib import sha256
import json
import sys
from unittest.mock import patch

import check188_worker as worker
from check_a011_moves import Moves,select,base,ce,ROOT,UNIT
from check_a011_merged import guard

audio=base.burst.partial


def reserve(build):
    def wrap(*args,**kwargs):
        file=ce.ROOT/UNIT
        if (ce.ROOT==ROOT or not ce.ROOT.name.startswith('receiver188-') or
            file.resolve(strict=True)!=file or file.stat().st_nlink!=1 or file.samefile(ROOT/UNIT)):
            raise ValueError('temporary build required')
        source=file.read_bytes()
        old=b'    video->next_poll = now + 20U;'
        assert source.count(old)==1
        file.write_bytes(source.replace(old,b'''    /* A touch read may block for 100 ms. Yield to the next ordinary
     * pump if that would consume the rest of a refused prompt's lease.
     * The pointer and unread queue remain owned by the window. */
    if (video->external91 && video->busy_deadline &&
        video->shared_audio_time + (uint32_t)(now-video->shared_audio_tick) + 100U
            >= video->busy_deadline)
        return 1;
'''+old))
        return build(*args,**kwargs)
    return wrap


def exercise(*args):
    tests=[]
    class Boundary(Moves):
        def setup(self,*values):
            super().setup(*values)
            tests.append(self)
    with patch.object(audio,'Partial',Boundary):
        rows=audio.checked(partial(audio.run,extended=True),*args)
    assert len(rows)==len(tests)==21
    for row,g in zip(rows,tests,strict=True):
        del row['touches']
        row.update(g.metrics())
        row['lost_sessions']=len(row.pop('losses'))
        times=[t for _,_,t in row.pop('refusal_times')]
        row['first_session_refused']=len(times)
        row['first_session_span_ms']=times[-1]-times[0] if times else 0
        assert row['last_blit_gap_ms']==33 and row['acknowledgements']==1
    return rows


def run(protect,packets):
    build=guard(ce.build)
    def frozen(fps,n,motion):
        assert (fps,n,motion)==(30,180,True)
        return list(packets)
    with patch.object(worker,'_build',partial(worker._build,handoff=True)), \
         patch.object(ce,'build',select(reserve(build) if protect else build)), \
         patch.object(audio.emu,'stress_frames',frozen):
        r=audio.candidate(exercise)
    assert not (r['installed'] or r['physical'] or r['release'])
    assert len(r['usb_cases'])==26 and r['controls']==10
    return dict(sizes=r['sizes'],usb=26,controls=10,cases=r['session'])


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed private comparison only')
    ref=base.reference('r6-move-pair')
    packets=tuple(audio.emu.stress_frames(30,180,motion=True))
    digest=sha256()
    for frame,_ in packets:
        digest.update(len(frame).to_bytes(4,'little'))
        digest.update(frame)
    assert digest.hexdigest()==ref['input_hash']
    before=run(False,packets)
    for a,b in zip(ref['cases'],before['cases'][:9],strict=True):
        assert a=={k:b[k] for k in a}
    after=run(True,packets)
    keys=('after','refusals','picture_order','video_ack','blit_count','touch_count',
          'acknowledgements','resources_released','last_blit_gap_ms')
    for a,b in zip(before['cases'],after['cases'],strict=True):
        assert all(a[k]==b[k] for k in keys)
        if a['original_complete'] and b['original_complete']:assert a['sha256']==b['sha256']
    print(json.dumps(dict(physical=False,installed=False,clock=ref['clock'],output=ref['output'],
                          input_hash=digest.hexdigest(),before=before,after=after),indent=2,allow_nan=False))
