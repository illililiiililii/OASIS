"""Bounded OASIS 51 observations. Never copy payloads or retain CPU state."""
from collections import Counter,defaultdict
from time import monotonic_ns
import json
import os
import gd13my_usb_pc as bridge
from hashlib import sha256
from unicorn import UC_HOOK_CODE
from oasis50_audio import AudioMonitor,PINS


class Phases(AudioMonitor):
    # ARM call/return RVAs audited on the pinned OASIS 50 join image.
    pairs={
        'submit_in':(0x1bb4,0x1bb8),'submit_out':(0x1a7c,0x1a80),
        'wait_in':(0x1bcc,0x1bd0),'wait_out':(0x1a98,0x1a9c),
        'sleep':(0x17b8,0x17bc),'complete':(0x160c,0x1610),
        'tls_rx':(0x4360,0x4364),'tls_tx':(0x3ad8,0x3ae8),
        'header':(0x404c,0x4050),'body':(0x434c,0x4350),
    }

    def __init__(self,image):
        super().__init__(image)
        digest=sha256(image).hexdigest()
        if digest in (PINS['pace'],PINS['cadence']):
            self.pairs={
                'submit_in':(0x1bdc,0x1be0),'submit_out':(0x1aa4,0x1aa8),
                'wait_in':(0x1bf4,0x1bf8),'wait_out':(0x1ac0,0x1ac4),
                'sleep':(0x17d8,0x17dc),'complete':(0x1618,0x161c),
                'tls_rx':(0x4388,0x438c),'tls_tx':(0x3b00,0x3b10),
                'header':(0x4074,0x4078),'body':(0x4374,0x4378),
            }
        elif digest!=PINS['join']:
            raise ValueError('no reviewed timing sites')
        self.ready_ab=os.getenv('OASIS_READY_AB51')=='1'
        self.initial=bridge.READY_POLL
        if self.ready_ab and self.initial:
            raise ValueError('start A/B with default host polling')
        self.reset_window()

    def reset_window(self):
        self.began={}
        self.spans=defaultdict(list)
        self.active=False
        self.startup=None
        self.reading=None
        self.packets=Counter()
        self.prev=None

    def install(self,cpu,lr,read):
        if self.bound:return
        super().install(cpu,lr,read)
        if self.bound:
            base=lr-self.lr
            for name,locations in self.pairs.items():
                for end,offset in enumerate(locations):
                    cpu.hook_add(UC_HOOK_CODE,self.boundary,(name,end),begin=base+offset,end=base+offset)

            # The initial Version exchange can have translated finish/read
            # before the clock anchor. Refresh just those instrumentation sites.
            cpu.ctl_remove_cache(base+0x1500,base+0x2000)

    def stamp(self):
        return self.clock(),monotonic_ns()//1000

    def add(self,key,a,b):
        if a and len(self.spans[key])<8192:
            self.spans[key].append((b[0]-a[0],b[1]-a[1]))

    def boundary(self,cpu,pc,size,tag):
        if not self.active:return
        name,end=tag
        now=self.stamp()
        if not end:
            if name=='submit_in':
                self.add('reissue',self.prev,now)
                self.prev=None
            self.began[name]=now
        else:
            if name=='wait_in':self.prev=now
            self.add(name,self.began.pop(name,None),now)

    def watch(self,port):
        super().watch(port)
        # This runs on the CE model thread. Time from first request to
        # handoff of a successful packet, including retries and scheduling.
        original=port.read_bulk_packet
        def trace(link,address,size):
            if self.active and self.reading is None:
                self.reading=self.stamp()
            data=original(link,address,size)
            if self.active and data is not None:
                now=self.stamp()
                self.add('bridge',self.reading,now)
                self.packets[len(data)]+=1
                self.reading=None
            return data
        port.read_bulk_packet=trace

    def note(self,kind,ch,code,n):
        super().note(kind,ch,code,n)
        if kind==1 and ch==4 and code==0:
            count=self.stats['music_data']
            if count==32 or (self.ready_ab and count in (384,736)):
                self.active=True
                self.startup=self.stamp()
                self.baseline=self.stats.copy()
            elif self.active and count in (352,704,1056):
                self.save()
                if self.ready_ab:
                    self.reset_window()
                    bridge.READY_POLL=count==352

    def save(self):
        if not self.active:return
        self.active=False
        self.add('window',self.startup,self.stamp())
        out={}
        for name,values in self.spans.items():
            if not values:continue
            ticks,wall=map(sorted,zip(*values))
            def summary(v):
                return [sum(v),v[len(v)//2],v[len(v)*95//100],v[-1]]
            out[name]=[len(ticks),summary(ticks),summary(wall)]
        print('timing51',json.dumps(dict(ready=bridge.READY_POLL,spans=out,packets=dict(self.packets),
              growth={k:self.stats[k]-self.baseline[k] for k in ('music_data','video_data',
              'music_ack_sent','video_ack_sent','lc_ms','lc_frames','wave_nonzero')})),flush=True)

    def finish(self):
        try:
            self.save()
        finally:
            bridge.READY_POLL=self.initial
            super().finish()
