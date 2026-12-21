"""Open media channel across rear ownership change, without STOP/START."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from oasis49_rear import Switch, Current, Bench, MUSIC, BASE, DEPS, run


class OpenStream(Switch):
    def waveOutWrite(self,*args):
        if self.mode=='wave_error' and self.armed:
            self.armed=False
            self.counts['driver_error']+=1
            return 1
        return super().waveOutWrite(*args)

    def send_video(self,index):
        if index==2:return super().send_video(index)
        self.sent=perf_counter_ns()
        Bench.send_video(self,index)

    def video_reply(self,flags,msg):
        if self.camera_active and msg[:2]==b'\x80\x04':
            assert not self.wave_opened
            self.camera_active=False
            self.service_frame(bytes([0,18,8,1]))
            # Old data before the picture and echo cannot count as resumed.
            self.service_frame(bytes(10)+MUSIC,4)
            return Current.video_reply(self,flags,msg)
        return super().video_reply(flags,msg)

    def dispatch_secure(self,ch,flags,msg):
        if self.started_video and ch==0 and msg[:2]==b'\x00\x0b':
            self.counts['barrier']+=1
            reply=bytes([0,12])+msg[2:]
            if self.mode=='stale_echo':
                # Different valid ping ID. No session regrant on that echo.
                reply=bytes([0,12,8,1 if msg[3:]!=bytes([1]) else 2])
            self.service_frame(reply)
            self.service_frame(bytes(10)+MUSIC,4)
            return
        return super().dispatch_secure(ch,flags,msg)


def trial(dll,creds,ctx,frames):
    points=('between','write_shared_audio')
    if '--baseline' not in sys.argv:points+=('receive_shared_audio','send_shared_audio_credit','wave_error','stale_echo')
    for point in points:
        g=OpenStream(dll,creds,ctx,frames.copy(),False,False)
        if point=='wave_error':
            g.prepare('between')
            g.mode=point
        elif point=='stale_echo':
            g.prepare('write_shared_audio')
            g.mode=point
        else:
            g.prepare(point)
        try:
            g.attach()
        finally:
            print(json.dumps(dict(point=point,counts=g.counts,focus=g.transitions,video=g.projected,
                  ack=g.video_acks,hidden=g.hidden_writes,credits=g.credits,resumed=g.accepted.count(MUSIC),
                  goodbye=g.replied,events=[s for s in g.debug if 'OASIS38' in s])),flush=True)
        assert g.run(g.entry,(BASE,0,0))==1
        assert not g.allocations and not g.reserved and not g.loaded and not g.hidden_writes
        assert g.replied and g.retired and g.authenticated and g.video_acks==12
        if point=='wave_error':
            assert not g.transitions and g.counts['driver_error']==g.counts['loss']==1
            assert not g.counts['barrier'] and MUSIC not in g.accepted
            continue
        assert g.transitions==[2,1]
        if point=='stale_echo':
            assert g.counts['barrier']==1 and MUSIC not in g.accepted
            continue
        if '--baseline' not in sys.argv:
            assert g.counts['barrier']==1 and g.accepted.count(MUSIC)==1


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with TemporaryDirectory(prefix='return49-') as tmp:
        run(Path(tmp),DEPS,True,candidate=trial,dev48='--baseline' in sys.argv,dev49='--baseline' not in sys.argv)
