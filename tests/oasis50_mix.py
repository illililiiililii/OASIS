"""ARM CE AAC DLL + receiver + FFmpeg video under a strict synthetic TLS peer."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from oasis41_chain import run
from oasis48_pipeline import Current, BASE, DEPS
from oasis50_dll import Library
from oasis50_compare import wrap,packets
from oasis50_audio import AudioMonitor
from verify_ff10 import WORK


class Dual:
    audio_loaded=False
    worker_closed=False

    def CloseHandle(self,h,*args):
        from measure_ce_pipeline import THREAD
        result=super().CloseHandle(h,*args)
        if h==THREAD:
            assert result and self.exited and not self.worker_closed
            self.worker_closed=True
        return result

    def mount_audio(self):
        if getattr(self,'prepared',False):
            path=WORK/'astra50/prepared/i30lc50.dll'
            fingerprint='a4368089f10f1573046e8ef1a26c09db4cc9b27b942b6e7685948f6d620ab6a0'
        else:
            path=WORK/'astra50/i30lc50.dll'
            fingerprint='01284e5b90be46906f40371dbc546ebefa67b59a030ba54d76e7b168fdaac5c1'
        assert sha256(path.read_bytes()).hexdigest()==fingerprint
        self.lc=Library.__new__(Library)
        self.lc.bind(path,self.cpu)
        self.audio_entry=self.lc.sym['entry50']-self.base
        assert self.run(self.audio_entry,(self.lc.base,1,0))==1

    def detach_audio(self):
        assert not self.audio_loaded
        assert self.run(self.audio_entry,(self.lc.base,0,0))==1
        assert not self.lc.reserved and not self.lc.committed

    def LoadLibraryW(self,ptr,*args):
        if self.text(ptr)==r'\DiskA\Application\NAVI\i30lc50.dll':
            assert not self.audio_loaded
            self.audio_loaded=True
            return self.lc.base
        return super().LoadLibraryW(ptr,*args)

    def GetProcAddressW(self,h,ptr,*args):
        if h==self.lc.base:
            assert self.audio_loaded
            return self.lc.sym[self.text(ptr)]
        return super().GetProcAddressW(h,ptr,*args)

    def FreeLibrary(self,h,*args):
        if h==self.lc.base:
            assert self.audio_loaded
            self.audio_loaded=False
            return 1
        return super().FreeLibrary(h,*args)


class Peer(Dual,Current):
    owner_timeout_us=60000000
    configs=0

    def service_frame(self,data,channel=0,flags=0,*args,**kw):
        if channel==4:
            if data==bytes([128,0,8,1]):
                data=bytes([128,0,8,4])
            elif data==bytes([128,1,8,10,16,0]):
                if self.omit_repeat and self.starts:
                    return super().service_frame(data,4)
                self.starts+=1
                super().service_frame(data,4)
                data=bytes.fromhex('00011190')
                self.configs+=1
        return super().service_frame(data,channel,flags,*args,**kw)

    def dispatch_secure(self,ch,flags,msg):
        if self.configs and ch==4 and msg==bytes([128,4,8,10,16,1]):
            if not self.started_video:
                # Let the peer open video independently of the 256-byte tail.
                self.service_frame(bytes([0,7,8,0,16,3]),3,4)
            self.configs-=1
            return
        if ch in (4,6) and msg[:2]==bytes([128,4]):
            assert msg==bytes([128,4,8,ch+6,16,1])
            self.credits.append(ch)
            return
        return super().dispatch_secure(ch,flags,msg)

    def send_video(self,index):
        if index==4:
            self.service_frame(bytes([128,2]),4)
            self.service_frame(bytes([128,1,8,10,16,0]),4)
            self.service_frame(bytes(10)+self.music,4)
        return super().send_video(index)


class Blocked(Peer):
    # A sender has already serialized more than four AUs. No WaveOut
    # slot can be retired. The link must still deliver video and GOODBYE.
    blocked=loss=busy=0

    def waveOutWrite(self,*args):
        if self.blocked:
            self.busy+=1
            return 33  # WAVERR_STILLPLAYING
        return super().waveOutWrite(*args)

    def dispatch_secure(self,ch,flags,msg):
        if self.blocked and not ch and msg==bytes([0,19,8,3,16,1]):
            self.loss+=1
            if self.late:
                # The new AAC START is independent of the focus grant.
                self.late_start()
            return
        return super().dispatch_secure(ch,flags,msg)

    def send_video(self,index):
        # Include both immediate shutdown and a one-frame longer drain.
        if index==(6 if self.earlier else 7):
            self.blocked=1
            for _ in range(11 if self.compact else 7):
                self.service_frame(bytes(10)+self.music,4)
        return super().send_video(index)

    def late_start(self):
        self.service_frame(bytes([128,2]),4)
        self.service_frame(bytes([128,1,8,10,16,0]),4)
        self.service_frame(bytes(10)+self.music,4)


class Resume(Blocked):
    # Re-grant the very same session. Queue an invalid echo and stale AU
    # before the valid echo to catch both early output and excess credits.
    def dispatch_secure(self,ch,flags,msg):
        if not ch and self.loss:
            if msg==bytes([0,19,8,6,16,0]):
                return
            if msg[:2]==bytes([0,11]):
                pong=bytes([0,12])+msg[2:]
                self.service_frame(pong[:-1]+bytes([pong[-1]^1]))
                self.service_frame(bytes(10)+self.music,4)
                self.service_frame(pong)
                for _ in range(2):
                    self.service_frame(bytes(10)+self.music,4)
                return
        old=self.loss
        result=super().dispatch_secure(ch,flags,msg)
        if self.loss!=old:
            self.blocked=0
            self.service_frame(bytes([0,18,8,1]))
        return result


def exercise(dll,creds,ctx,frames,*,prepared=False,overload=False,resume=False,compact=False,late=False,earlier=False,omit_repeat=False):
    g=(Resume if resume else Blocked if overload else Peer)(dll,creds,ctx,frames.copy(),False,False)
    g.user_exit,g.slot_count,g.mode=True,4,'scalar'
    g.compact = compact
    g.starts,g.omit_repeat=0,omit_repeat
    g.late,g.earlier = late,earlier
    g.ack_ms=[]
    g.checks=[]
    from array import array
    import av
    au=bytes(list(packets())[3])
    ref=av.CodecContext.create('aac_fixed','r')
    ref.extradata=bytes.fromhex('1190')
    def block():
        frame,=ref.decode(av.Packet(au))
        return [x>>16 for pair in zip(*(array('i',bytes(p)) for p in frame.planes)) for x in pair][:2048]
    first,second=block(),block()
    assert any(first)
    g.music=wrap(au)
    g.guide=b'\x70\x17'*320
    g.mount()
    g.prepared=prepared
    g.mount_audio()
    monitor=AudioMonitor(dll.read_bytes())
    monitor.clock=lambda:g.ms
    monitor.install(g.cpu,g.base+monitor.lr,g.cpu.mem_read)
    try:
        g.attach()
    finally:
        print('stats',dict(monitor.stats),'wave',len(g.accepted),'auth',g.authenticated,g.debug[-4:])
    g.detach_audio()
    assert g.run(g.entry,(BASE,0,0))==1
    assert g.authenticated and g.retired and g.replied and not g.allocations and not g.loaded
    # The model retains the (entry,arg) tuple after exit. Named events
    # belong to the simulated stock application. Per-job handles must close.
    assert g.exited and g.worker_closed and not g.local_open
    assert not (g.transfers or g.pipes or g.wave_opened or g.wave_slots or g.reserved)
    if g.compact: assert not g.handles
    assert all(h[2] for h in g.handles.values())
    print('worker closed, remaining named events',len(g.handles))
    assert g.projected==12 and g.video_acks==12
    if overload:
        assert g.busy and g.loss==monitor.stats['lc_congestion_loss']==1
        assert monitor.stats['lc_unload']==1 and not monitor.stats['lc_residual']
        assert monitor.stats['lc_late_retired']==int(late)
        if resume:
            assert monitor.stats['peer_pong']==2 and monitor.stats['lc_rejoin']==1
            assert monitor.stats['music_start']==2+int(late) and monitor.stats['lc_open']==3
            assert monitor.stats['lc_frames']==(13 if g.compact else 9)
            if late and not earlier:
                assert len(g.accepted)==4 and monitor.stats['music_ack_sent']==5
            else:
                assert monitor.stats['music_ack_sent']==7
            assert g.accepted[3]==array('h',first[:1920]).tobytes()
            print('same session recovered, stale echo ignored, fresh PCM')
            return
        if late:
            assert monitor.stats['music_start']==3 and monitor.stats['music_config']==3
            assert monitor.stats['lc_open']==2 and monitor.stats['lc_frames']==11
            assert len(g.accepted)==3
            print('late START after focus loss, no new decode, video and GOODBYE intact')
        assert monitor.stats['music_ack_sent']==5
        print('overload, no early credits, video and shutdown intact')
        return
    assert monitor.stats['lc_restart_adts']==int(omit_repeat)
    assert monitor.stats['lc_frames']==3 and monitor.stats['lc_open']==2
    assert monitor.stats['lc_unload']==1 and not monitor.stats['lc_residual']
    assert len(g.accepted)==3 and 6 in g.credits
    assert monitor.stats['music_stop']==1 and monitor.stats['guide_stop']==1
    assert monitor.stats['music_ack_sent']==5-int(omit_repeat) and monitor.stats['guide_ack_sent']==1
    assert monitor.stats['touch_down']==monitor.stats['touch_up']==2
    assert g.accepted[0]==array('h',(6000+int(x/4) for x in first[:1920])).tobytes()
    assert g.accepted[1]==array('h',(first+second)[1920:3840]).tobytes()
    assert g.accepted[2]==array('h',first[:1920]).tobytes()
    print('mixed, carry, restart: three exact blocks')


if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser()
    group=cli.add_mutually_exclusive_group()
    group.add_argument('--pace',dest='profile',action='store_const',const='pace')
    group.add_argument('--cadence',dest='profile',action='store_const',const='cadence')
    group.add_argument('--focus57',dest='profile',action='store_const',const='focus57')
    group.add_argument('--retire56',dest='profile',action='store_const',const='retire56')
    group.add_argument('--claim56',dest='profile',action='store_const',const='claim56')
    group.add_argument('--trace55',dest='profile',action='store_const',const='trace55')
    group.add_argument('--owner54',dest='profile',action='store_const',const='owner54')
    group.add_argument('--compact54',dest='profile',action='store_const',const='compact54')
    group.add_argument('--recover51',dest='profile',action='store_const',const='recover51')
    profile=cli.parse_args().profile or 'lc'
    def test(*args):
        if profile=='focus57':
            exercise(*args,compact=True,prepared=True,omit_repeat=True)
        if profile in ('retire56','focus57'):
            for regrant in (False,True):
                exercise(*args,compact=True,prepared=True,overload=True,late=True,resume=regrant)
            exercise(*args,compact=True,prepared=True,overload=True,late=True,resume=True,earlier=True)
        exercise(*args,compact=profile in ('compact54','owner54','trace55','claim56','retire56','focus57'),prepared=profile!='lc')
        if profile in ('cadence','recover51','compact54','owner54','trace55','claim56','retire56','focus57'):
            exercise(*args,compact=profile in ('compact54','owner54','trace55','claim56','retire56','focus57'),prepared=True,overload=True)
        if profile in ('recover51','compact54','owner54','trace55','claim56','retire56','focus57'):
            exercise(*args,compact=profile in ('compact54','owner54','trace55','claim56','retire56','focus57'),prepared=True,overload=True,resume=True)
    with TemporaryDirectory() as tmp:
        run(Path(tmp),DEPS,True,candidate=test,
            dev49=True,audio50=profile)
