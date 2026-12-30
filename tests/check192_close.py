"""A peer can close a guidance channel without sending a separate STOP."""
import json
import subprocess
import sys
from unittest.mock import patch

from check188_worker import ROOT,ce
from check191_return import Repeat,check,BASE,emu
from check190_split import Split

PRIOR='6652c52f'


class Close(Repeat):
    delayed_close=False
    closed=False

    def service_frame(self,data,channel=0,flags=0,*args,**kw):
        if channel==6 and data==bytes([128,2]) and len(self.credits)==2:
            assert not self.closed
            self.closed=True
            data,flags=bytes([0,9]),4
        return super().service_frame(data,channel,flags,*args,**kw)

    def waveOutWrite(self,*args):
        rc=super().waveOutWrite(*args)
        if self.delayed_close and len(self.accepted)==2:
            self.header=args[1]
            self.put(self.header+16,19)  # DONE and INQUEUE together
        return rc

    def send_video(self,index):
        super().send_video(index)
        if index==8 and self.delayed_close:
            assert self.header and self.wave_opened
            self.put(self.header+16,2)
        if index==9 and self.delayed_close:
            assert self.header and self.wave_opened
            self.put(self.header+16,3)
            self.header=None
        if index in (10,11):
            assert bool(self.signals189.get(0x6203))==self.wave_opened
            self.observations.append((index,self.wave_opened))


def trial(dll,creds,ctx,prior):
    results=[]
    for delayed in (False,True):
        frames=[f for f,_ in emu.stress_frames(30,12,motion=True)]
        g=Close(dll,creds,ctx,frames,False,False)
        g.other=b'\x80\x0c'*320
        g.delayed_close=delayed
        g.observations=[]
        g.mount()
        g.attach()
        assert g.run(g.entry,(BASE,0,0))==1
        assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
        assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                    g.wave_opened or g.wave_slots or g.handles or g.signals189)
        assert g.projected==g.video_acks==len(g.checks)==len(set(g.checks))==12
        assert set(g.published189)==set(Split.names) and g.credits==[6,6] and g.closed
        assert g.accepted==[g.guide*6,g.other*6] and g.resets==2
        assert g.observations==[(i,i>=8 and (prior or (delayed and i<10)))
                                for i in (2,3,4,8,9,10,11)],g.observations
        results.append(dict(delayed=delayed,wave=g.observations,closed=g.resets,
                            blocks=len(g.accepted),guide_acks=len(g.credits),
                            video=g.projected,video_acks=g.video_acks))
    return dict(prior=prior,reference=PRIOR,results=results)


if __name__=='__main__':
    if sys.argv[1:] not in ([],['prior']):
        raise ValueError('prior or current only')
    prior=len(sys.argv)>1
    build=ce.build
    def selected(*args,**kw):
        path=ce.ROOT/'src/ce/ce_aa_projection.c'
        assert path.resolve()==path and ce.ROOT!=ROOT and ce.ROOT.name.startswith('receiver188-')
        if prior:
            path.write_bytes(subprocess.check_output(
                ['git','show',PRIOR+':src/ce/ce_aa_projection.c'],cwd=ROOT))
        return build(*args,**kw)
    with patch.object(ce,'build',selected):
        print(json.dumps(check(lambda *a:trial(*a,prior),split=True,idle=True),indent=2))
