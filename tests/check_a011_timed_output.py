"""Measure the first guide resubmission after a finite driver outage on isolated R13 ARM."""
from hashlib import sha256
import json
import sys

from check_a011_retry_timing import Panel,trial,reference,runner
from check_a011_pair import verify_handoff,sizing13,R13

audio=trial.audio


class TimedOutput(Panel):
    """Only waveOutWrite availability varies. Neither the fixture nor the receiver clock changes."""
    def timed_setup(self,after,duration):
        self.setup(after,0)
        self.unavailable_ms=duration
        self.start_ms=None
        self.recovered=None

    def waveOutWrite(self,*args):
        blocked=False
        if len(self.accepted)==self.after:
            if self.start_ms is None:self.start_ms=self.ms
            blocked=self.ms-self.start_ms<self.unavailable_ms
            self.budget=len(self.attempts)+int(blocked)
        rc=super().waveOutWrite(*args)
        assert rc==(33 if blocked else 0)
        if self.start_ms is not None and not blocked and self.recovered is None:
            self.recovered=self.ms-self.start_ms
        return rc


def one(allocations,path,creds,ctx,packets,after,duration):
    g=TimedOutput(path,creds,ctx,packets,False,False)
    g.timed_setup(after,duration)
    g.mount()
    g.attach()
    assert g.run(g.entry,(audio.BASE,0,0))==1
    assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
    assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                g.wave_opened or g.wave_slots or g.handles or g.signals189)
    assert allocations=={(16,62052)} and set(g.published189)==set(g.names)
    assert g.resets==len(g.losses)+1==g.published189.count('OASIS.77.Wave')
    assert g.session==12+len(g.losses) and g.credits==[6]
    assert g.projected==g.video_acks==len(g.checks)==len(set(g.checks))==len(packets)
    assert [e[:3] for e in g.touch_reports]==list(g.gesture)
    data=g.metrics()
    assert data['last_blit_gap_ms']==33 and data['touch_count']==32
    hits=[t-g.start_ms for session,_,t in g.attempts]
    assert hits and hits[0]==0 and hits==sorted(hits) and hits[-1]<duration<=g.recovered
    if g.losses:
        assert len(g.losses)==1 and g.losses[0][0]==12 and g.losses[0][-1]>=250
        assert g.accepted==g.original[:after]+[g.next_block()*6]
    else:
        assert g.accepted==g.original and g.recovered<250
    return dict(after=after,unavailable_ms=duration,refused_at_ms=hits,accepted_ms=g.recovered,
                original_complete=not g.losses,session=g.session,losses=g.losses,credits=len(g.credits),
                bytes=sum(map(len,g.accepted)),pcm=sha256(b''.join(g.accepted)).hexdigest(),
                returned=True,video_ack=g.video_acks,displayed=data['blit_count'],
                gap_ms=data['max_blit_gap_ms'],last_gap_ms=data['last_blit_gap_ms'],
                order=data['picture_order'],touches=data['touch_count'])


def exercise(allocations,path,creds,ctx):
    verify_handoff((path.parent/'i30nav.dll').read_bytes(),R13)
    packets=[p for p,_ in audio.emu.stress_frames(30,180,motion=True)]
    digest=sha256()
    for p in packets:
        digest.update(len(p).to_bytes(4,'little'))
        digest.update(p)
    previous=reference('r10-retry-input')['session']
    assert digest.hexdigest()==previous['input_hash']
    rows=[]
    for duration in (200,233,234,235,249,250):
        for after in (1,3):
            # Keep all 180 moving frames even when the original session is lost.
            row=one(allocations,path,creds,ctx,packets,after,duration)
            control,=[r for r in previous['cases'] if r['after']==after and r['refusals']==99]
            assert row['order']==control['picture_order'] and row['displayed']==row['video_ack']==180
            print(after,duration,row['session'],row['accepted_ms'],file=sys.stderr,flush=True)
            rows.append(row)
    assert len({r['pcm'] for r in rows if r['original_complete']})==1
    return dict(input_hash=digest.hexdigest(),rows=rows,clock='simulated ms',speaker_verified=False)


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('closed R13 peer only')
    result=runner.verify(lambda *args:audio.checked(exercise,*args),swipe=True,display_retry=True,
                         retry_read=True,wave_open=True,version_return=True,version_event=True)
    assert result['identity']=='temporary laboratory' and result['composition']==sizing13()['sources']
    assert not any(result[k] for k in ('physical','installed','release'))
    assert len(result['usb_cases'])==26 and result['controls']==10
    return result


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
