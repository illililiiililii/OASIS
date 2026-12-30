"""BT peer asks again for music after an already retired USB prompt."""
import json
import subprocess
import sys
from unittest.mock import patch
from check188_worker import ce,ROOT
from check196_fragment import Exact,check,one

BASELINE='100463bd'


class Rejoin(Exact):
    # Keep the first grant and every guide credit, including the last one.
    requested200=False
    replied200=False
    opens=0

    def waveOutOpen(self,handle,device,fmt,callback,instance,flags,*args):
        rc=super().waveOutOpen(handle,device,fmt,callback,instance,flags,*args)
        if not flags and not rc:self.opens+=1
        return rc

    def send_video(self,index):
        super().send_video(index)
        if index==27:
            assert len(self.credits)==12 and not self.wave_opened and self.opens==1
            assert not self.signals189.get(0x6203)
            self.requested200=True
            self.service_frame(bytes([0,18,8,1]))
        if index in (30,35,40):
            assert self.replied200 and self.wave_opened==bool(self.signals189.get(0x6203))
            type(self).seen.append([index,self.wave_opened,self.opens])

    def dispatch_secure(self,ch,flags,msg):
        if self.requested200 and not ch and msg[:2]==bytes([0,19]):
            assert not self.replied200 and flags==11 and msg==bytes([0,19,8,6,16,0])
            self.replied200=True
            return
        return super().dispatch_secure(ch,flags,msg)


def exercise(*args):
    Rejoin.seen=[]
    row=one(*args,2048,12,False,peer=Rejoin,held_at_end=prior)
    assert [x[0] for x in Rejoin.seen]==[30,35,40]
    return dict(**row,media_request=1,media_reply=6,owner=Rejoin.seen)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    if sys.argv[1:] not in ([],['prior']):raise ValueError('prior or current')
    prior=len(sys.argv)>1
    build=ce.build
    def selected(*args,**kw):
        path=ce.ROOT/'src/ce/ce_aa_projection.c'
        assert path.resolve()==path and ce.ROOT!=ROOT and ce.ROOT.name.startswith('receiver188-')
        if prior:
            path.write_bytes(subprocess.check_output(
                ['git','show',BASELINE+':src/ce/ce_aa_projection.c'],cwd=ROOT))
        return build(*args,**kw)
    with patch.object(ce,'build',selected):
        r=check(exercise,split=True,idle=True,packet=True)
    print(json.dumps(dict(**r,prior=prior),indent=2))
    assert r['session']['owner']==[[i,prior,2 if prior else 1] for i in (30,35,40)]
