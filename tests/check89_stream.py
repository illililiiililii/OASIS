"""Local two-clock channel isolation. No phone/USB, speaker, production keys or ACK override."""
from array import array
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from queue import Queue
from statistics import median
from threading import Event, Thread
from time import perf_counter, sleep

import av
from check80_native import Loop, Output, DiagnosticSink, quiet, identity, packets, wrap, synthetic_h264


AU=1024/48000


class Video(DiagnosticSink):
    def __init__(self):
        super().__init__(quiet)
        self.dec=av.CodecContext.create('h264','r')
        self.dec.thread_count=1
        self.frames=0
        self.digest=sha256()

    def packet(self, channel, kind, timestamp, data):
        super().packet(channel,kind,timestamp,data)
        if kind!='video':return
        frame,=self.dec.decode(av.Packet(data))
        assert (frame.width,frame.height)==(800,480) and frame.format.name=='yuv420p'
        for plane in frame.planes:
            view=memoryview(plane)
            if plane.line_size==plane.width:
                self.digest.update(view[:plane.height*plane.width])
            else:
                for row in range(plane.height):
                    start=row*plane.line_size
                    self.digest.update(view[start:start+plane.width])
        self.frames+=1


class Samples(Output):
    def __init__(self, consumption):
        super().__init__()
        self.free=Event()
        self.free.set()
        self.q=Queue(1)
        self.step=AU*100/consumption
        self.pcm=sha256()
        self.nonzero=0
        self.played=[]
        self.guide=sha256()
        self.thread=Thread(target=self.render)
        self.thread.start()

    def render(self):
        while True:
            data=self.q.get()
            if data is None:return
            sleep(self.step)
            self.pcm.update(data)
            self.nonzero+=bool(data.strip(b'\x00'))
            self.played.append(perf_counter())
            self.free.set()

    def push(self,kind,data):
        if kind=='guidance':
            super().push(kind,data)
            self.guide.update(data)
            return
        assert self.free.is_set() and kind=='audio' and data[:3]==b'\xff\xf1\x4c' and data[3]>>6==2
        assert ((int.from_bytes(data[3:6],'big')>>5)&8191)==len(data) and not data[6]&3
        if self.decoder is None:
            self.decoder=av.CodecContext.create('aac_fixed','r')
        frame,=self.decoder.decode(av.Packet(data))
        assert (frame.samples,frame.layout.name,frame.sample_rate,frame.format.name)==(1024,'stereo',48000,'s32p')
        pcm=b''.join(bytes(memoryview(p)[:4096]) for p in frame.planes)
        assert len(pcm)==8192
        self.digest.update(pcm)
        self.counts[kind]+=1
        self.free.clear()
        self.q.put_nowait(pcm)

    def drain(self):
        assert self.free.wait(2)
        self.q.put(None,timeout=1)
        self.thread.join(2)
        assert not self.thread.is_alive() and self.q.empty()


def measure(creds,music,video,supply,consumption,shared):
    link=Loop(creds)
    display=Video()
    link.hu.sink=display
    link.start()
    # Source pacing and the single output slot are independent. The CE receiver
    # is not emulated here. All real native ACKs follow actual sink acceptance.
    pcm=Samples(consumption)
    link.hu.audio=pcm
    done=Counter()
    vp=[]
    spans={ch:[] for ch in (3,4,6)}
    guide=array('h',[((t%32)-16)*256 for t in range(320)]).tobytes()
    length=len(music)*AU
    streams={3:(len(video),1/30,0),4:(len(music),AU*100/supply,0),6:(9,.020,length/3)}
    start=perf_counter()
    block_s=0
    try:
        while True:
            now=perf_counter()
            if now-start>20:raise TimeoutError('two clock replay')
            todo=sorted((base+done[k]*dt,k) for k,(n,dt,base) in streams.items() if done[k]<n)
            if not todo:break
            slot=pcm.free.is_set()
            if not shared and not slot:
                ready=[pair for pair in todo if pair[1]!=4]
                if ready and ready[0][0]<=now-start:
                    todo=ready
                else:
                    pcm.free.wait(max(0,start+ready[0][0]-now) if ready else 1)
                    continue
            due,k=todo[0]
            if due>now-start:
                sleep(due-(now-start))
            if k==4 and not pcm.free.is_set():
                t=perf_counter()
                assert pcm.free.wait(2)
                block_s+=perf_counter()-t
            i=done[k]
            data=music[i] if k==4 else video[i] if k==3 else guide
            t=perf_counter()
            link.packet(k,int((i*AU if k==4 else due)*1000000),data)
            end=perf_counter()
            spans[k].append(end-t)
            done[k]+=1
            if k==3:vp.append(end-start)
    finally:
        pcm.drain()
    assert done=={3:len(video),4:len(music),6:9}
    assert pcm.counts==dict(audio=len(music),guidance=9) and pcm.nonzero>=len(music)*.90
    assert pcm.digest.digest()==pcm.pcm.digest() and len(pcm.played)==len(music)
    assert pcm.guide.digest()==sha256(guide*9).digest()
    assert display.frames==len(video) and not display.dec.decode(None)
    link.finish()
    ms=lambda x:round(x*1000,3)
    return dict(source=supply,sink=consumption,ordering='shared' if shared else 'ready',
                ack=dict(done),played=len(pcm.played),nonzero=pcm.nonzero,
                slot_wait_ms=ms(block_s),last_video_ms=ms(vp[-1]),
                max_video_gap_ms=ms(max(y-x for x,y in zip(vp,vp[1:]))),
                on_time=sum(t<=length for t in vp),sink_duration_ms=ms(pcm.played[-1]-start),
                ack_median_ms={k:ms(median(v)) for k,v in spans.items()},
                pcm=pcm.pcm.hexdigest(),guide=pcm.guide.hexdigest(),video=display.digest.hexdigest())


if __name__=='__main__':
    import sys
    if not __debug__:raise ValueError('assertions required')
    seq=[wrap(bytes(p)) for p in packets()]*3
    frames=synthetic_h264(av)*21
    assert len(seq)==99 and len(frames)==63
    checks=set()
    with identity(Path(sys.argv[1])) as creds:
        for i,(s,c) in enumerate([(100,100),(100,70),(70,100),(100,50),(50,100),(100,30),(30,100)]):
            for shared in (bool(i%2),not i%2):
                a=measure(creds,seq,frames,s,c,shared)
                checks.add((a['pcm'],a['guide'],a['video']))
                assert len(checks)==1
                print(json.dumps(a),flush=True)
