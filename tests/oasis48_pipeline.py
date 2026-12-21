"""Two strict synthetic AA targets. All timing is PC host wall time under Unicorn."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from verify_ff10 import WORK
from oasis47_video import Phone, BASE, run, exercise
from oasis47_compare import Meter, DEPS, build_enrolled
from oasis47_preempt import Interrupted, verify
from oasis37_pcm import Music

ARENA=0x38000000


class Arena:
    committed=high=reserved=peak_total=0

    def mount(self):
        return super().mount(WORK/'astra48/pressure/i30sf48.dll')

    def LoadLibraryW(self,ptr,*_):
        assert self.text(ptr)==r'\DiskA\Application\NAVI\i30sf48.dll'
        assert not self.loaded
        self.loaded=self.mode!='missing'
        return BASE if self.loaded else 0

    def measure(self):
        self.peak_total=max(self.peak_total,self.committed+sum(v[0] for v in self.allocations.values()))

    def allocate(self,*args,**kw):
        p=super().allocate(*args,**kw)
        self.measure()
        return p

    def VirtualAlloc(self,addr,n,kind,prot,*_):
        assert prot==4 and n and n%65536==0
        if kind==0x2000:
            assert addr==0 and not self.reserved and n==4194304
            if self.mode=='reserve_fail':return 0
            self.reserved=n
            return ARENA
        assert kind==0x1000 and addr==ARENA+self.committed and self.committed+n<=self.reserved
        if self.mode=='commit_fail':return 0
        self.cpu.mem_map(addr,n)
        self.committed+=n
        self.high=max(self.high,self.committed)
        self.measure()
        return addr

    def VirtualFree(self,addr,n,kind,*_):
        assert self.reserved and addr==ARENA and n==0 and kind==0x8000
        if self.committed:self.cpu.mem_unmap(addr,self.committed)
        self.committed=self.reserved=0
        return 1


class Current(Arena,Phone): pass
class BreakIn(Arena,Interrupted):
    def SendMessageTimeout(self,*args):
        if self.mode=='drag' and self.blocked and args[2]==2 and self.gesture_index==2:
            # Even a UI thread stalled on DISABLE must not defer UP.
            assert [e[:3] for e in self.touch_reports]==[(0,0,0),(1,0,0)]
            self.ms+=100
            print('UP before delayed DISABLE',flush=True)
        return super().SendMessageTimeout(*args)


class Sample(Meter):
    def GetClientRect(self,*args):
        rc=super().GetClientRect(*args)
        i=len(self.touch)
        if i<len(self.sampled) and len(self.recheck)==i:
            self.recheck.append((perf_counter_ns()-self.sampled[i])/1e6)
        return rc


class NewSample(Arena,Sample): pass


def compare(dll,creds,ctx,frames):
    folder=dll.parent.parent
    previous=build_enrolled(folder,DEPS,folder/'service.json',True,True,dev47=True)
    for mode in ('dev47','dev48','dev48','dev47'):
        old=mode=='dev47'
        g=(Sample if old else NewSample)(previous if old else dll,creds,ctx,frames.copy(),False,False)
        g.user_exit,g.slot_count,g.mode=True,4,mode
        g.focus_probe=True
        g.ack_ms,g.touch,g.sampled,g.ping,g.recheck=[],[],[],[],[]
        g.music,g.guide=b'\x20\x4e\xe0\xb1'*960,b'\x70\x17'*320
        g.mount()
        g.attach()
        assert g.run(g.entry,(BASE,0,0))==1
        assert g.authenticated and g.replied and g.retired and not g.allocations and not g.loaded
        assert g.control_order==[(i,i) for i in range(12)]
        assert g.video_acks==g.projected==len(g.ack_ms)==12
        assert g.accepted[0]==b'\xf8\x2a\xe8\x03'*960
        assert [e[:3] for e in g.touch_reports]==list(g.gesture)
        assert any('O47 scalar ready' in s for s in g.debug)
        if not old:assert g.high and not g.reserved
        record={'mode':mode,'heap':g.peak_bytes,'pcm_blocks':len(g.accepted),
                'peak':g.peak_bytes if old else g.peak_total,'virtual_commit':0 if old else g.high}
        for k,a in [('ack',g.ack_ms),('ping',g.ping),('touch',g.touch),('rect',g.recheck)]:
            record[k]=[round(x,3) for x in a]
        print(json.dumps(record),flush=True)
    baseline=None
    for cls,image in [(Phone,previous),(Current,dll)]:
        g=cls(image,creds,ctx,frames.copy(),False,False)
        g.mode,g.user_exit,g.slot_count='reject',True,4
        g.reject_rgb565=True
        g.checks,g.ack_ms=[],[]
        g.music,g.guide=b'\x20\x4e\xe0\xb1'*960,b'\x70\x17'*320
        g.mount()
        g.attach()
        assert g.run(g.entry,(BASE,0,0))==1
        # The capture hook sees the initial rejected RGB565 attempt too.
        assert g.rejected_rgb565 and g.video_acks==g.projected==12 and len(g.checks)==13
        assert g.checks.pop(0)==2642284231
        assert not g.loaded and not g.allocations and g.replied and g.retired
        if baseline is None:baseline=g.checks
        assert baseline==g.checks
        print('bgra',cls.__name__,getattr(g,'peak_total',g.peak_bytes),g.checks,flush=True)


class Stream(Music,Current):
    video_reply=Music.video_reply


def burst(g,fragment):
    g.mode='burst'
    g.checks=[]
    g.plan(2,True)
    g.fragment=fragment
    g.mount()
    g.attach()
    assert g.run(g.entry,(BASE,0,0))==1
    assert g.authenticated and g.replied and g.retired
    assert g.video_acks==g.projected==12 and not g.loaded and not g.reserved
    assert [e[:3] for e in g.touch_reports]==list(g.gesture)
    assert not g.wave_opened and not g.wave_slots and not g.allocations and not any(g.stack)
    assert all(h[2] for h in g.handles.values())
    assert g.packets==15 and g.blocks==46 and not g.samples
    assert g.credits[12:]==[4]*15 and g.credits[:12].count(6)==6
    assert bool(g.short_reads)==fragment
    print('burst',fragment,g.short_reads,g.counts,g.blocks,g.credits,g.peak_total,flush=True)


def trial(dll,creds,ctx,frames):
    exercise(dll,creds,ctx,frames,Current)
    verify(dll,creds,ctx,frames,BreakIn)
    for frag in (False,True):burst(Stream(dll,creds,ctx,frames.copy(),False,False),frag)
    compare(dll,creds,ctx,frames)
    for mode in ('reserve_fail','commit_fail'):
        g=Current(dll,creds,ctx,frames.copy(),False,False)
        g.mode,g.user_exit,g.slot_count=mode,True,4
        g.checks,g.ack_ms=[],[]
        g.music,g.guide=b'\x20\x4e\xe0\xb1'*960,b'\x70\x17'*320
        g.mount()
        g.attach()
        assert g.run(g.entry,(BASE,0,0))==1
        assert not g.loaded and not g.reserved and not g.allocations
        assert g.projected==g.video_acks==12 and g.replied and g.retired
        assert any('O47 h264bsd fallback' in s for s in g.debug)
        print(mode,'fallback',g.projected,g.peak_total,flush=True)
    # After one invalid NAL, AUD-only traffic must not hold the last map indefinitely.
    packets=frames[:2]+[b'\x00\x00\x01\xe5\x10']+[b'\x00\x00\x01\x09\xf0']*92
    g=Current(dll,creds,ctx,packets,False,False)
    g.mode,g.user_exit,g.slot_count='headers',True,4
    g.checks,g.ack_ms=[],[]
    g.music,g.guide=b'\x20\x4e\xe0\xb1'*960,b'\x70\x17'*320
    g.mount()
    g.attach()
    assert g.run(g.entry,(BASE,0,0))==1
    print('headers',g.projected,g.video_acks,len(g.allocations),g.debug[-5:],flush=True)
    assert g.projected==2 and g.video_acks==92
    assert not g.loaded and not g.reserved and not g.allocations and not g.wave_opened
    assert not g.touch_armed and not g.wave_slots


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with TemporaryDirectory(prefix='oasis48-') as tmp:
        run(Path(tmp),DEPS,True,candidate=trial,dev48=True)
