"""Strict closed peer. Use A010 video and audio DLLs with the mixed ARM receiver."""
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from unittest.mock import patch

from check188_worker import check,emu,DYNAMIC
import oasis50_mix as mix
from verify_ff10 import Native,DEC


def mount_audio(g):
    path,=[p for p in DYNAMIC if p.name=='i30lc50.dll']
    assert g.prepared and sha256(path.read_bytes()).hexdigest()==DYNAMIC[path]
    g.lc=mix.Library.__new__(mix.Library)
    g.lc.bind(path,g.cpu)
    g.audio_entry=g.lc.sym['entry50']-g.base
    assert g.run(g.audio_entry,(g.lc.base,1,0))==1


class Observed:
    names=('OASIS.61.Service','OASIS.96.MusicUSB','OASIS.77.Monitor','OASIS.77.Wave','OASIS.61.SW')

    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.signals189={}
        self.published189=[]
        self.instances.append(self)

    def CreateEventW(self,attrs,manual,initial,name,*args):
        label=self.text(name) if name else ''
        if label not in self.names:
            return super().CreateEventW(attrs,manual,initial,name,*args)
        h=0x6200+self.names.index(label)
        assert not attrs and manual==1 and not initial and h not in self.signals189
        self.signals189[h]=False
        self.event_error=0
        return h

    def EventModify(self,h,op,*args):
        if h not in self.signals189:
            return super().EventModify(h,op,*args)
        assert op in (2,3) and self.signals189[h]==(op==2)
        self.signals189[h]=op==3
        if op==3:
            self.published189.append(self.names[h-0x6200])
        return 1

    def CloseHandle(self,h,*args):
        if h not in self.signals189:
            return super().CloseHandle(h,*args)
        assert self.signals189.pop(h) is False
        return 1

    def waveOutWrite(self,*args):
        assert all(self.signals189.get(h) for h in range(0x6200,0x6204))
        idx,rem=divmod(args[1]-self.playback_base-20,32)
        assert 0<=idx<self.slot_count and rem==0
        result=super().waveOutWrite(*args)
        if not result:
            self.submitted|=1<<idx
        return result

    submitted=0

    def LocalFree(self,h,*args):
        if h!=getattr(self,'playback_base',None):
            return super().LocalFree(h,*args)
        # Current I30Playback keeps a successful-submit bitmap after the two
        # borrowed callback pointers. Check all three words independently.
        size,mapped,zero_init=self.allocations[h]
        assert zero_init and size==20+self.slot_count*(32+3840)+12
        assert not self.wave_opened and not self.wave_slots
        assert self.word(h)==self.word(h+8)==0
        assert bytes(self.cpu.mem_read(h+size-12,8))==bytes(8)
        assert self.word(h+size-4)==self.submitted
        self.submitted=0
        self.cpu.mem_unmap(h,mapped)
        del self.allocations[h]
        self.playback_base=None
        return 0


def session(dll,creds,ctx):
    assert sha256(DEC.read_bytes()).hexdigest()==DYNAMIC[DEC]
    frames=[f for f,_ in emu.stress_frames(30,12,motion=True)]
    cases={}
    with patch.object(mix.Current,'mount',Native.mount), \
         patch.object(mix.Current,'LoadLibraryW',Native.LoadLibraryW), \
         patch.object(mix.Dual,'mount_audio',mount_audio):
        for name,kw in [('guide_restart',dict(omit_repeat=True)),
                        ('late',dict(overload=True,late=True)),
                        ('resume',dict(overload=True,late=True,resume=True))]:
            output=StringIO()
            try:
                with redirect_stdout(output):
                    kind='Resume' if kw.get('resume') else 'Blocked' if kw.get('overload') else 'Peer'
                    observed=type('Observed'+kind,(Observed,getattr(mix,kind)),dict(instances=[]))
                    with patch.object(mix,kind,observed):
                        mix.exercise(dll,creds,ctx,frames,compact=True,prepared=True,**kw)
                    peer,=observed.instances
                    assert not peer.signals189 and set(peer.published189)==set(Observed.names)
                    assert len(peer.checks)==12 and len(set(peer.checks))>1
            except Exception:
                print(name,output.getvalue()[-900:],flush=True)
                raise
            cases[name]=dict(video=12,acks=12,worker_closed=True,
                             outcome=output.getvalue().splitlines()[-1],route=peer.published189,
                             different_frames=len(set(peer.checks)),accepted=len(peer.accepted))
    return cases


if __name__=='__main__':
    print(json.dumps(check(session),indent=2))
