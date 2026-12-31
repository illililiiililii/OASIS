"""Compare real ARM pointer releases across consecutive failed OEM reads, isolated only."""
from functools import partial
from hashlib import sha256
import json
import sys
from unittest.mock import patch

from check_a011_retry_timing import Panel,trial,reference,runner
from check_a011_pair import sizing12,verify_handoff,R12
from check_a011_yield_rear import audit as rear
from oasis_a011_receiver import SPACED_PROJECTION,UNIT


class Repeat(Panel):
    gesture=((0,60,82),(1,60,82),(0,612,247),(1,612,247))

    def setup(self,after,budget):
        super().setup(after,budget)
        self.read_timeouts=[]
        self.disabled_receipts=[]
        self.pointer_ticks=[]

    def SendMessageTimeout(self,w,code,request,detail,flags,timeout,result,*extra):
        start=self.ms
        if request==2 and len(self.read_timeouts)==3 and not self.disabled_receipts:
            self.disabled_receipts.append([start,len(self.pointer_ticks)])
        if not request and self.gesture_index==1 and len(self.read_timeouts)<self.depth:
            # Reuse the peer's original timeout path, never advance a product clock here.
            self.tested_ipc_timeout=False
            rc=super().SendMessageTimeout(w,code,request,detail,flags,timeout,result,*extra)
            assert not rc and self.ms-start==timeout==100 and self.gesture_index==1
            self.read_timeouts.append(start)
            return rc
        return super().SendMessageTimeout(w,code,request,detail,flags,timeout,result,*extra)

    def dispatch_secure(self,*args):
        n=len(self.touch_reports)
        result=super().dispatch_secure(*args)
        if len(self.touch_reports)!=n:
            assert len(self.touch_reports)==n+1
            self.pointer_ticks.append(self.ms)
        return result


def exercise(path,*args,packets,extended):
    verify_handoff((path.parent/'i30nav.dll').read_bytes(),R12)
    audio=trial.audio
    def frozen(fps,n,motion):
        assert (fps,n,motion)==(30,180,True)
        return list(packets)
    results=[]
    for count in (1,2,3):
        instances=[]
        class Contact(Repeat):
            depth=count
            def setup(self,*args):
                super().setup(*args)
                instances.append(self)
        with patch.object(audio.emu,'stress_frames',frozen),patch.object(audio,'Partial',Contact):
            row,=audio.checked(partial(audio.run_matrix,matrix=((3,0),)),path,*args)
        g,=instances
        assert row['normal_playback_pass'] and row['resources_released'] and not g.losses
        assert len(g.pointer_ticks)==4 and len(g.read_timeouts)==count and len(g.disabled_receipts)==int(count==3)
        if g.disabled_receipts:assert g.disabled_receipts[0][1]==2 and g.disabled_receipts[0][0]>=g.pointer_ticks[1]
        assert g.pointer_ticks==sorted(g.pointer_ticks) and g.pointer_ticks[0]<=g.read_timeouts[0] and g.pointer_ticks[1]>=g.read_timeouts[-1]+100
        results.append(dict(timeouts=count,release=g.pointer_ticks[1]-g.pointer_ticks[0],last=g.pointer_ticks[-1]-g.pointer_ticks[0],
                            max_gap=max(b-a for a,b in zip(g.blits,g.blits[1:])),
                            after_last_timeout=g.pointer_ticks[1]-g.read_timeouts[-1]-100,disable=len(g.disabled_receipts),
                            frames=g.video_acks,pcm=row['sha256'],order=sha256(repr(g.checks).encode()).hexdigest()))
    if extended:
        with patch.object(audio.emu,'stress_frames',frozen):
            check=audio.checked(rear,path,*args)
        assert json.loads(json.dumps(check))==reference('r10-yield-rear')['session']
    return results


def run():
    if not __debug__ or sys.argv[1:] not in ([],['--after-up'],['--boundary']):raise ValueError('isolated timeout comparison')
    packets=tuple(trial.audio.emu.stress_frames(30,180,motion=True))
    digest=sha256()
    for data,_ in packets:
        digest.update(len(data).to_bytes(4,'little'))
        digest.update(data)
    assert digest.hexdigest()==reference('r12-guide-matrix')['input_hash']
    results=[]
    if sys.argv[1:]:
        import oasis_a011_receiver as driver
        from check_a011_ui_yield import after_up,contact_boundary
        boundary=sys.argv[1:]==['--boundary']
        change=contact_boundary if boundary else after_up
        before=reference('r12-pointer-delays')['before']
        build=driver.observe_acquire
        with patch.object(driver,'observe_acquire',lambda raw:change(build(raw))):
            data=runner.verify(partial(exercise,packets=packets,extended=True),
                               swipe=True,display_retry=True,retry_read=True,wave_open=True,
                               version_return=True)
        unit='4f7c2726da624dc05b379be85a86e629f907445b93f12c30153f4a45788453d6'
        if boundary:unit='add17ec9a3ffe256cc5cfd0d80ca717679ae8fd4b877c2e5afd24bfa1e1dbfb1'
        assert data['composition']==sizing12()['sources']|{UNIT:unit}
        assert not any(data[k] for k in ('physical','installed','release'))
        for a,b in zip(before,data['session'],strict=True):
            assert all(a[k]==b[k] for k in ('timeouts','disable','frames','pcm','order','release'))
        return dict(physical=False,installed=False,clock='simulated ms',source=unit,
                    before=before,after=data['session'],preemption_cases=2)
    for enabled in (False,True):
        data=runner.verify(partial(exercise,packets=packets,extended=enabled),
                           swipe=True,display_retry=True,retry_read=True,wave_open=True,
                           version_return=True,space_read=enabled)
        expected=sizing12()['sources']
        assert data['composition']==(expected|{UNIT:SPACED_PROJECTION} if enabled else expected)
        assert not any(data[k] for k in ('physical','installed','release'))
        results.append(data['session'])
        print(enabled,[(r['timeouts'],r['release'],r['max_gap']) for r in results[-1]],file=sys.stderr,flush=True)
    for a,b in zip(*results,strict=True):
        assert all(a[k]==b[k] for k in ('timeouts','disable','frames','pcm','order'))
    return dict(physical=False,installed=False,clock='simulated ms',before=results[0],
                after=results[1],preemption_cases=2)


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
