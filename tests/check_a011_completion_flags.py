"""Exercise the split guide hand-off and actual settings reader on conflicting evidence."""
from hashlib import sha256

from check_a011_release_edge import Edge,BASE,emu
from check_a011_lease import FLAGS,AudioPreemption
from check_a011_bt import Return
from check_a011_handoff import reference


class Guard(Edge):
    changed=False
    rear_checked=False

    def bulk(self,pipe,callback,context,flag,size,data,pa):
        edge=flag&0x80 and self.video_acks==3 and self.pending[:2]==bytes([0,11])
        rc=super().bulk(pipe,callback,context,flag,size,data,pa)
        if edge:
            assert rc and not self.changed and not self.released
            self.changed=True
            if self.when=='busy':
                assert self.word(self.header+16)==18
                self.put(self.header+16,self.flags)
            else:
                assert self.returned and self.header is None
                if self.rear:
                    self.camera_active=True
        return rc

    def WaitForSingleObject(self,h,timeout,*args):
        if h==22 and self.camera_active:
            assert self.rear and self.changed and not self.released and not timeout
            self.rear_checked=True
        return super().WaitForSingleObject(h,timeout,*args)

    def waveOutClose(self,*args):
        if not self.camera_active:
            return super().waveOutClose(*args)
        # Return models rear entry during a denied second open. Here
        # stock already owns the screen when the first device closes.
        assert self.rear_checked and self.rear and self.changed and self.returned
        assert self.video_acks==3 and self.resets==1 and not self.denied and not self.error
        assert not self.released and not self.wave_slots and self.wave_opened
        return super(Return,self).waveOutClose(*args)

    def waveOutReset(self,*args):
        if self.header:
            assert self.changed and self.word(self.header+16)==self.flags
            self.finish()
            self.cancelled=True
        return super().waveOutReset(*args)

    def finish(self):
        if self.changed and self.when=='busy':
            assert self.header and self.wave_opened and self.video_acks==3
            assert len(self.wave_slots)==16 and self.signals189.get(0x6203)
            self.put(self.header+16,3)
            self.header=None
        else:
            super().finish()

    def dispatch_secure(self,ch,flags,msg):
        rc=super().dispatch_secure(ch,flags,msg)
        if not ch and msg==bytes([0,19,8,3,16,0]):
            assert self.released and self.camera_active==self.rear
            assert not self.wave_slots and not self.wave_opened
            self.camera_active=False
        return rc

    def send_video(self,index):
        assert not self.camera_active and index==len(self.samples)
        bits=sum(FLAGS[self.names[h-0x6200]] for h,v in self.signals189.items() if v)
        assert bits&~18==137 and bool(bits&16)==self.wave_opened
        self.samples.append(bits)
        super().send_video(index)


def guards_only(allocations,dll,creds,ctx):
    reference_rows=reference('r8-release-edge')['cases']
    frames=[f for f,_ in emu.stress_frames(30,12,motion=True)]
    rows=[]
    for flags,rear in ((2,False),(19,False),(3,True),(3,False)):
        g=Guard(dll,creds,ctx,frames.copy(),False,False)
        g.flags,g.rear=flags,rear
        g.when='read' if flags==3 else 'busy'
        g.next_guide=True
        g.other=b'\x80\x0c'*320
        g.observed=[]
        g.samples=[]
        g.mount()
        g.attach()
        assert g.run(g.entry,(BASE,0,0))==1
        assert g.authenticated and g.retired and g.replied and g.worker_closed and g.exited
        assert not (g.allocations or g.loaded or g.local_open or g.transfers or g.pipes or
                    g.wave_opened or g.wave_slots or g.handles or g.signals189 or g.header or g.camera_active)
        assert g.changed and g.released and g.granted and set(g.published189)==set(g.names)
        assert g.rear_checked==rear and g.returned==(flags==3) and g.cancelled==(flags!=3)
        assert g.projected==g.video_acks==len(g.checks)==len(set(g.checks))==len(frames)
        assert sha256(repr(g.checks).encode()).hexdigest()==reference_rows[0]['picture']
        assert allocations=={(16,62052)} and g.resets==g.published189.count('OASIS.77.Wave')==2
        assert g.accepted==[g.guide*6,g.other*6] and g.credits==[6,6]
        assert g.observed==([9] if flags==3 and not rear else [5,6,7,8,9])
        assert [i for i,x in enumerate(g.samples) if x&16]==[0,1,2,3]+g.observed
        g.samples.append(0)
        AudioPreemption().run_arm('ce_a011_lease.c','-DA011_SAMPLES='+','.join(map(str,g.samples)))
        rows.append(dict(flags=flags,rear=rear,cancelled=g.cancelled,held=g.observed,route=g.samples,
                         video=g.video_acks,guide_acks=len(g.credits)))
    return dict(cases=rows,speaker_verified=False)
