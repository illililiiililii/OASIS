"""Cold R12 baseline vs drained AAC restart. PC isolated ARM peer only."""
import json
import sys
from functools import partial
from hashlib import sha256
from unittest.mock import patch

from check_a011_pair import sizing12
from check_a011_restart_input import worker,DIR,payload,R12,NEW,Library,ASC,clips,checked,reference
from check_a011_route_open import verify,fixed_peer,emu
import oasis_a011_receiver as driver


def measure(alloc,dll,creds,ctx,*,path,frames,au,decoded,mode,observe=False,full_mix_probe=False,r13=False):
    if r13 and (full_mix_probe or not observe or mode!='refusal'):
        raise ValueError('isolated R13 refusal path only')
    if full_mix_probe and (not observe or mode!='refusal'):
        raise ValueError('isolated full mix observer requires the refusal path')
    from contextlib import redirect_stdout
    from io import StringIO
    mix=worker.mix
    def mount(g):
        assert g.prepared and sha256(path.read_bytes()).hexdigest()==NEW
        g.lc=Library.__new__(Library)
        g.lc.bind(path,g.cpu)
        g.audio_entry=g.lc.sym['entry50']-g.base
        assert g.run(g.audio_entry,(g.lc.base,1,0))==1
        if observe:
            from check_a011_wave_boundary import Boundary
            import pefile
            with pefile.PE(data=dll.read_bytes()) as pe:
                if full_mix_probe:
                    from check_a011_wave_boundary import MixBoundary
                    g.capture_head=MixBoundary(pe,lambda:g.ms)
                else:
                    g.capture_head=Boundary(pe,lambda:g.ms,drained=not r13,r13=r13)
            g.capture_head.install(g.cpu,g.base,g.cpu.mem_read)
    class Peer(worker.Observed,mix.Peer):
        instances=[]
        writes=[]
        held=None
        denied=None
        def send_video(self,index):
            if index==4:self.restart_tick=self.ms
            return super().send_video(index)
        def waveOutWrite(self,*args):
            header=args[1]
            def pcm(h):
                assert self.word(h+4)==3840
                return bytes(self.cpu.mem_read(self.word(h),3840))
            if self.held:
                h,prior=self.held
                assert h!=header and pcm(h)==prior and self.word(h+16)==mode
                self.put(h+16,3)
                self.held=None
            if mode=='refusal' and len(self.accepted)==2:
                current=(header,pcm(header),len(self.credits))
                if self.denied is None:
                    self.denied=current
                    self.writes.append([self.ms,33])
                    return 33
                assert self.denied==current
                self.denied=False
            code=super().waveOutWrite(*args)
            assert not code
            if isinstance(mode,int) and len(self.accepted)==2:
                self.held=(header,pcm(header))
                self.put(header+16,mode)
            self.writes.append([self.ms,code])
            return code
    with fixed_peer(frames),patch.object(mix,'Peer',Peer), \
         patch.object(mix.Current,'mount',worker.Native.mount), \
         patch.object(mix.Current,'LoadLibraryW',worker.Native.LoadLibraryW), \
         patch.object(mix.Dual,'mount_audio',mount),patch.object(mix,'packets',lambda:[au[7:]]*4), \
         redirect_stdout(StringIO()):
        mix.exercise(dll,creds,ctx,[x for x,_ in frames],prepared=True,compact=True,omit_repeat=True)
    g,=Peer.instances
    assert g.music==au and alloc=={(4,15972)} and g.authenticated and g.exited
    assert not (g.allocations or g.signals189 or g.handles or g.wave_opened or g.wave_slots)
    assert g.video_acks==len(g.checks)==12 and len(g.accepted)==3
    assert g.accepted[-1]==decoded[:3840] and g.held is None
    if mode=='refusal':
        assert g.denied is False and [c for t,c in g.writes]==[0,0,33,0]
    else:
        assert [c for t,c in g.writes]==[0,0,0]
    assert g.writes[1][0]<=g.restart_tick<=g.writes[2][0]
    if observe:
        rows=g.capture_head.finish()
        assert len(rows)==len(g.writes)
        assert all(a['result']==rc and a['begin']<=u<=a['end'] for a,(u,rc) in zip(rows,g.writes,strict=True))
        assert all(a['frames']==960 and a['nonzero']==bool(any(b)) and a['sha256']==sha256(b).hexdigest()
                   for a,b in zip([w for w in rows if not w['result']],g.accepted,strict=True))
        if r13:
            assert [row['result'] for row in rows]==[0,0,33,0]
            assert rows[2]['sha256']==rows[3]['sha256']
            return dict(call=g.capture_head.call,wave=[row['result'] for row in rows],
                        hashes=[row['sha256'] for row in rows],video_ack=g.video_acks,
                        retry_ms=rows[3]['begin']-rows[2]['begin'])
        if full_mix_probe:
            assert [r['result'] for r in rows]==[0,0,33,0]
            assert rows[2]['sha256']==rows[3]['sha256'] and len(g.capture_head.blocks)==1
            assert g.capture_head.blocks==[0]
            return dict(call=g.capture_head.call,full_mix_indices=g.capture_head.blocks,
                        wave=[r['result'] for r in rows],hashes=[r['sha256'] for r in rows],
                        video_ack=g.video_acks)
        return dict(call=g.capture_head.call,submitted=len(rows),accepted=len(g.accepted),
                    zero_frames=sum(w['frames'] for w in rows if not w['nonzero']),
                    restart=rows[-1]['sha256'],video_ack=g.video_acks)
    return dict(start_ms=g.restart_tick,submissions=g.writes,delay_ms=g.writes[-1][0]-g.restart_tick,
                hashes=[sha256(x).hexdigest() for x in g.accepted],
                video=sha256(repr(g.checks).encode()).hexdigest(),acks=g.video_acks)


def run():
    frames=tuple(emu.stress_frames(30,12,motion=True))
    assert sha256(b''.join(f for f,_ in frames)).hexdigest()==reference('r6-preempt')['guard']['motion']
    path=DIR/'i30lc50.dll'
    assert path.read_bytes()==payload(R12)
    au=clips(37)[0]
    decoder=Library(path)
    assert decoder.start(ASC)==0
    decoded=decoder.decode(au,True)
    assert decoder.stop()==0
    decoder.detach()
    assert sha256(decoded).hexdigest()==reference('r12-restart-input')['first_decoded_sha256']
    observer=sys.argv[1:]==['--observe']
    def exercise(*args):
        if observer:
            return checked(lambda *a:measure(*a,path=path,frames=frames,au=au,decoded=decoded,
                                             mode='refusal',observe=True),*args)
        return {str(mode):checked(lambda *a:measure(*a,path=path,frames=frames,au=au,decoded=decoded,mode=mode),*args)
                for mode in ('idle',18,2,19,'refusal')}
    cases=[]
    for enabled in ((True,) if observer else (False,True)):
        mix=worker.mix
        with patch.object(mix,'AudioMonitor',partial(mix.AudioMonitor,drained_trial=enabled)):
            r=verify(exercise,swipe=True,display_retry=True,retry_read=True,wave_open=True,version_return=True,media_head=enabled)
        assert not any(r[k] for k in ('physical','release','installed'))
        assert len(r['usb_cases'])==26 and r['controls']==10
        unit=r['composition'][driver.UNIT]
        assert r['composition']==sizing12()['sources']|{driver.UNIT:unit}
        assert enabled==(unit!=sizing12()['sources'][driver.UNIT])
        if enabled:assert unit==driver.DRAINED_PROJECTION
        if observer:
            return dict(physical=False,installed=False,synthetic=True,source=unit,**r['session'])
        cases.append(dict(source=unit,bytes=r['sizes']['i30usb.dll'],paths=r['session']))
        print('drained',enabled,{k:v['delay_ms'] for k,v in r['session'].items()},file=sys.stderr,flush=True)
    old,new=[r['paths'] for r in cases]
    for mode in old:
        assert all(old[mode][k]==new[mode][k]==old['idle'][k] for k in ('hashes','video','acks'))
        assert old[mode]['start_ms']==new[mode]['start_ms']
        if mode in ('18','2','19'):assert old[mode]==new[mode],mode
    return dict(physical=False,installed=False,synthetic=True,clock='ARM peer ms',cases=cases)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--observe']):raise ValueError('strict checks required')
    print(json.dumps(run(),indent=2))
