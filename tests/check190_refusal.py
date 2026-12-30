"""The prior worker refuses missing USB preference. Errors remain errors on both."""
import json
from check188_worker import check,emu
from check190_split import Split,BASE


class Refusal(Split):
    def GetFileAttributesW(self,path,*args):
        if self.text(path)==r'\DiskA3\i30-aa-usb-audio.opt':
            self.event_error=self.error
            return self.marker
        return super().GetFileAttributesW(path,*args)

    def waveOutOpen(self,*args):
        result=super().waveOutOpen(*args)
        if self.no_format:
            assert args[5]==1
            return 32
        return result


def refusals(dll,creds,ctx,*,before=False):
    frames=[f for f,_ in emu.stress_frames(30,12,motion=True)]
    result={}
    for label,marker,error in [('missing',0xffffffff,2),('unreadable',0xffffffff,5),
                               ('directory',16,0),('format',0xffffffff,2)]:
        if label=='missing' and not before:
            continue
        g=Refusal(dll,creds,ctx,frames.copy(),False,False)
        g.marker,g.error,g.no_format=marker,error,label=='format'
        g.mount()
        g.attach()
        assert g.run(g.entry,(BASE,0,0))==1
        assert g.authenticated and g.services is None and not g.requested
        assert not (g.accepted or g.credits or g.wave_opened or g.wave_slots or g.allocations or
                    g.signals189 or g.published189 or g.transfers or g.pipes or g.handles or
                    g.projected or g.video_acks or g.loaded or g.local_open)
        result[label]=dict(authenticated=g.authenticated,services=False,submitted=len(g.accepted),
                           queries=g.playback_queries)
    return result


if __name__=='__main__':
    import sys
    if sys.argv[1:]==['split']:
        print(json.dumps(check(refusals,split=True),indent=2))
    elif len(sys.argv)==1:
        print(json.dumps(check(lambda *args:refusals(*args,before=True)),indent=2))
    else:
        raise ValueError('choose prior or split')
