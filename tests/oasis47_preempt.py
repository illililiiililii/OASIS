"""Transient foreground loss during a drag or immediately before conversion."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
from oasis47_video import Phone,run,BASE


class Interrupted(Phone):
    gesture=((0,0,0),(2,400,240),(0,20,20),(1,20,20))
    stale=False
    blocked=0

    def SendMessageTimeout(self,*args):
        before=self.gesture_index
        rc=super().SendMessageTimeout(*args)
        if self.mode=='drag' and before==1 and self.gesture_index==2:
            self.stale=True
        return rc

    def GetClientRect(self,*args):
        if self.stale or (self.mode=='worker' and self.worker and self.video_acks==4):
            self.blocked+=1
            self.stale=False
            return 0
        return super().GetClientRect(*args)


def verify(dll,creds,ctx,frames,phone=Interrupted):
    for mode in ('drag','worker'):
        g=phone(dll,creds,ctx,frames.copy(),False,False)
        if mode=='worker':g.gesture=Phone.gesture
        g.mode,g.user_exit,g.slot_count=mode,True,4
        g.checks,g.ack_ms=[],[]
        g.music,g.guide=b'\x20\x4e\xe0\xb1'*960,b'\x70\x17'*320
        g.mount()
        g.attach()
        assert g.run(g.entry,(BASE,0,0))==1
        assert g.authenticated and g.replied and g.retired and not g.allocations and not g.loaded
        assert g.video_acks==12 and g.blocked==1 and g.projected==12-int(mode=='worker')
        expected=list(g.gesture)
        if mode=='drag':expected[1]=(1,0,0)
        assert [e[:3] for e in g.touch_reports]==expected
        assert not g.touch_armed and g.accepted[0]==b'\xf8\x2a\xe8\x03'*960
        print(mode,g.projected,g.video_acks,len(g.touch_reports),g.blocked,flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with TemporaryDirectory(prefix='oasis47-') as tmp:
        run(Path(tmp),Path(os.environ['LOCALAPPDATA'])/'i30-gd13my/aare-build',True,candidate=verify)
