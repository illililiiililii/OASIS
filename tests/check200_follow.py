"""After the BT request, require a new guide to open, fail or lose focus safely."""
from unittest.mock import patch
import json
from pathlib import Path
import check191_return as prompt
import check191_integrated as route
from check189_session import Observed
from check196_fragment import Exact,check
from check196_regress import exercise


class Media:
    asked200=False
    granted200=False

    def send_video(self,index):
        if index==4:
            assert not self.asked200 and not self.header and self.resets==1
            assert not self.wave_opened and not self.signals189.get(0x6203)
            self.asked200=True
            self.service_frame(bytes([0,18,8,1]))
        if index==5:
            assert self.granted200 and not self.wave_opened and self.resets==1
            assert self.published189.count('OASIS.77.Wave')==1
            Media.grants+=1
        super().send_video(index)

    def dispatch_secure(self,ch,flags,msg):
        if self.asked200 and not self.granted200 and not ch and msg[:2]==bytes([0,19]):
            assert flags==11 and msg==bytes([0,19,8,6,16,0])
            self.granted200=True
            return
        return super().dispatch_secure(ch,flags,msg)


class Follow(Media,prompt.Repeat):
    pass


class Interrupt(Media,route.DenySecond):
    pass


def integrated(*args):
    original=exercise(*args)
    doc=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'
    for name,control in [('integrated','combined191-arm'),('close','close192-after')]:
        ref=json.loads((doc/(control+'.json')).read_bytes())['session']
        assert json.loads(json.dumps(original[name]))==ref
    Media.grants=0
    old=Observed.LocalFree
    def free(g,h,*values):
        if h==getattr(g,'playback_base',None):
            return Exact.LocalFree(g,h,*values)
        return old(g,h,*values)
    with patch.object(Observed,'LocalFree',free),patch.object(prompt,'Repeat',Follow),patch.object(route,'DenySecond',Interrupt):
        after=dict(denied=route.denial(*args),rear=route.denial(*args,preempt=True),
                   repeat=prompt.repeat(*args,released=True),
                   picture_first=prompt.repeat(*args,released=True,picture_first=True))
    assert Media.grants==6
    assert all(original['integrated'][k]==v for k,v in after.items())
    return dict(regression196=True,media_grants=Media.grants,after=after)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    print(json.dumps(check(integrated,split=True,idle=True,packet=True),indent=2))
