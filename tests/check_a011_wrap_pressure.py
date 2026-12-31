"""R9 USB guidance. Reject a previously returned header on its second lap."""
from hashlib import sha256
import json
import sys

from check196_fragment import Exact,one,BASE,emu
from check205_arm import checked
from check_a011_source import installed_r9


def recovery(dll,creds,ctx,peer):
    # An interrupted prompt cannot satisfy one(). Require the old prefix
    # and a different subsequent prompt, without counting it as a retry.
    frames=[f for f,_ in emu.stress_frames(30,42,motion=True)]
    g=peer(dll,creds,ctx,frames,False,False)
    g.setup([2048]*12)
    g.mount()
    g.attach()
    assert g.run(g.entry,(BASE,0,0))==1
    assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
    assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                g.wave_opened or g.wave_slots or g.handles or g.signals189)
    assert g.projected==g.video_acks==len(g.checks)==len(set(g.checks))==42
    assert set(g.published189)==set(g.names) and not g.held[-1]
    assert g.lost and g.resumed and g.credits==[6]*5 and len(g.windows)==4
    return dict(size=2048,count=12,video=42,original_complete=False,
                original_credits=4,blocks=19,bytes=len(g.old),sha256=sha256(g.old).hexdigest(),
                loss_ms=g.lost,loss_after_seen_ms=g.lost-g.reached,
                next_session=13,next_credits=1,next_bytes=len(g.accepted[0]))


def audit(allocations,*args,retry=False,swipe=False):
    rows=[]
    for slot in ((3,0) if retry else (0,3)):
        for rejects in (((5,4,1,0) if retry else (0,1,4,5)) if slot==3 else (0,1,5)):
            class Returned(Exact):
                def __init__(self,*values):
                    super().__init__(*values)
                    self.slot_count=16
                    self.frozen=None
                    self.reached=None
                    self.released=None
                    self.refusals=[]
                    self.blits=[]
                    self.offered=None
                    self.lost=None
                    self.resumed=False
                    self.yields=[]
                    instances.append(self)

                def Sleep(self,ms,*rest):
                    if self.refusals and self.wave_opened and len(self.accepted)==slot+16:
                        self.yields.append((self.ms,ms))
                    return super().Sleep(ms,*rest)

                def SendMessageTimeout(self,w,code,request,detail,*rest):
                    if detail:assert (w,code,request,detail)==(0x9000,0x8002,0,0x4f415033 if swipe else 0x4f415032)
                    return super().SendMessageTimeout(w,code,request,0,*rest)

                def StretchDIBits(self,*values):
                    rc=super().StretchDIBits(*values)
                    assert rc==1
                    self.blits.append(self.ms)
                    return rc

                def dispatch_secure(self,ch,flags,msg):
                    if not ch and msg==bytes([0,19,8,3,16,1]):
                        assert (slot,rejects)==(3,5) and not self.lost and flags==11
                        assert not self.wave_opened and not self.wave_slots and self.playback_base is None
                        assert not self.signals189.get(0x6203) and len(self.refusals)==5
                        assert self.credits==[6]*4 and len(self.accepted)==19
                        self.old=b''.join(self.accepted)
                        assert self.old==self.reference[:4*12288+3*3840]
                        self.lost=self.ms
                        self.service_frame(bytes([128,2]),6)
                        self.service_frame(bytes([0,18,8,3]))
                        return
                    if self.lost and not ch and msg==bytes([0,19,8,2,16,0]):
                        assert flags==11 and self.wave_opened and not self.resumed
                        self.resumed=True
                        self.accepted=[]
                        self.fresh=b'\x15\x07'*320
                        self.service_frame(bytes([128,1,8,13,16,0]),6)
                        self.service_frame(bytes(10)+self.fresh,6)
                        return
                    if self.lost and ch==6 and msg[:2]==bytes([128,4]):
                        assert self.resumed and msg==bytes([128,4,8,13,16,1])
                        assert self.accepted==[self.fresh*6] and self.credits==[6]*4
                        self.credits.append(6)
                        self.close_prompt()
                        return
                    return super().dispatch_secure(ch,flags,msg)

                def waveOutWrite(self,dev,h,size,*values):
                    if self.lost:
                        assert self.resumed and not self.accepted
                        return super().waveOutWrite(dev,h,size,*values)
                    idx=len(self.accepted)
                    if self.frozen:assert h!=self.frozen[0]
                    if idx==slot+16:
                        assert self.released is not None and not self.frozen
                        assert self.word(h+16)==3 and h==self.playback_base+20+32*slot
                        assert len(self.credits)==4 and self.wave_opened and h in self.wave_slots
                        data=bytes(self.cpu.mem_read(self.word(h),self.word(h+4)))
                        if self.offered is None:self.offered=(h,data)
                        assert self.offered==(h,data)
                        if len(self.refusals)<rejects:
                            self.refusals.append(self.ms)
                            return 33
                    rc=super().waveOutWrite(dev,h,size,*values)
                    if idx==slot:
                        assert not rc and not self.frozen
                        pos=self.word(h)
                        self.frozen=h,pos,self.word(h+4),bytes(self.cpu.mem_read(pos,3840))
                        self.put(h+16,19)
                    return rc

                def send_video(self,index):
                    if self.frozen:
                        h,pos,length,original=self.frozen
                        assert self.wave_opened and self.signals189[0x6203] and h in self.wave_slots
                        assert (self.word(h),self.word(h+4))==(pos,length)
                        assert bytes(self.cpu.mem_read(pos,3840))==original
                        assert len(self.accepted)<=slot+16
                        if len(self.accepted)==slot+16:
                            assert len(self.credits)==4
                            if self.reached is None:
                                assert self.word(h+16)==19
                                self.reached=self.ms
                                self.put(h+16,2)
                            elif self.ms-self.reached>=48:
                                assert self.word(h+16)==2
                                self.released=self.ms
                                self.put(h+16,3)
                                self.frozen=None
                    return super().send_video(index)

            instances=[]
            try:
                if (slot,rejects)==(3,5) and not retry:
                    row=recovery(*args,Returned)
                else:
                    row=one(*args,2048,12,False,peer=Returned)
                    row.pop('denied_once')
                    row.update(original_complete=True,original_credits=12)
            except Exception:
                if instances:
                    g=instances[0]
                    print('failed',slot,rejects,len(g.accepted),len(g.credits),g.reached,
                          g.released,g.refusals,len(g.blits),g.yields,file=sys.stderr,flush=True)
                raise
            g,=instances
            assert g.offered and len(g.refusals)==rejects and not g.frozen
            assert g.released-g.reached>=48 and len(g.blits)==42
            if not g.lost:assert g.windows[-1][2]==48 and row['bytes']==147456
            gaps=[b-a for a,b in zip(g.blits,g.blits[1:])]
            row.update(slot=slot,denials=rejects,hold_ms=g.released-g.reached,
                       last_denial_ms=g.refusals[-1]-g.refusals[0] if rejects else None,
                       credits=len(g.credits),max_gap_ms=max(gaps),tail_gap_ms=gaps[-1],
                       picture_order=sha256(repr(g.checks).encode()).hexdigest())
            rows.append(row)
            print('verified',slot,rejects,row['hold_ms'],row['max_gap_ms'],file=sys.stderr,flush=True)
    rows.sort(key=lambda r:(r['slot'],r['denials']))
    assert len({r['sha256'] for r in rows if r['original_complete']})==len({r['picture_order'] for r in rows})==1
    assert allocations=={(16,62052)} and sum(r['original_complete'] for r in rows)==(7 if retry else 6)
    return dict(revision='R10-private' if swipe else 'R9-private-retry' if retry else 'A011-R9',physical=False,installed=False,clock='simulated ms',cases=rows)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('isolated peer only')
    report={}
    with installed_r9('Route205Packet',exercise=lambda *args:report.update(checked(audit,*args))) as (_,files,raw):
        assert len(raw)==253440 and len(report['cases'])==7
    assert not files
    print(json.dumps(report,indent=2,allow_nan=False))
