"""PC ARM/WinUSB isolation. No WinCE scheduler, driver stack or system audio."""
from hashlib import sha256
import os
from pathlib import Path
import ssl
import struct
import sys
from time import monotonic, sleep, time_ns

from oasis48_pipeline import Current, BASE
from oasis47_phone import selection as legacy, lab
from oasis50_audio import selection, AudioMonitor
import phone20 as usb


class Direct(Current):
    gesture=()
    mode='scalar'
    slot_count=4
    handoff_limit=500
    owner_timeout_us=65000000
    pending_read=None
    error=None
    bulk=usb.Direct.bulk
    complete=usb.Direct.complete
    GetLocalTime=usb.Direct.GetLocalTime

    def __init__(self,dll,files,monitor):
        self.started=monotonic()
        self.monitor=monitor
        self.trace=[]
        self.checks=[]
        # The inherited fixture has an unused BIO peer. Only USB handles
        # reads and writes. No test phone messages enter this session.
        super().__init__(dll,files,ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER),[b'unused'],False,False)
        self.bt_mic_format=True
        self.mount()
        monitor.clock=lambda:int((monotonic()-self.started)*32768)
        monitor.install(self.cpu,self.base+monitor.lr,self.cpu.mem_read)
        assert monitor.bound

    def CeGenRandom(self,n,dest,*_):
        self.cpu.mem_write(dest,os.urandom(n))
        return 1

    def GetSystemTimeAsFileTime(self,addr,*_):
        self.cpu.mem_write(addr,struct.pack('<Q',time_ns()//100+116444736000000000))
        return 0

    def GetTickCount(self,*_):
        return int((monotonic()-self.started)*1000)

    def Sleep(self,ms,*_):
        sleep(min(ms,20)/1000)
        return 0

    def WaitForSingleObject(self,h,ms,*args):
        if h==self.local_handle:
            if self.GetTickCount()>=35000 or self.monitor.stats['music_data']>=450:
                self.requested=True
        return super().WaitForSingleObject(h,ms,*args)

    def close_transfer(self,h,*args):
        if self.pending_read and self.pending_read[0]==h:self.pending_read=None
        return super().close_transfer(h,*args)

    def EventModify(self,h,op,*args):
        if h==3 and op==3:
            self.retired=True
            return 1
        return super().EventModify(h,op,*args)

    def waveOutWrite(self,dev,hdr,size,*args):
        # In this model no media is retained or sent to the host output.
        assert dev==0x4321 and hdr in self.wave_slots and size==32
        self.put(hdr+16,3)
        return 0


class Rendered(Direct):
    nonzero=0
    blocks=0

    def waveOutWrite(self,dev,hdr,size,*args):
        result=super().waveOutWrite(dev,hdr,size,*args)
        assert self.word(hdr+4)==3840
        self.blocks+=1
        self.nonzero+=int(any(self.cpu.mem_read(self.word(hdr),3840)))
        return result


def prepare(name):
    assert name in ('null','adts','raw','lc')
    _,dll,_,pins=selection(name,lab.WORK/'astra50',legacy(['--samsung','--dev49']))
    image=dll.read_bytes()
    assert sha256(image).hexdigest()==pins[dll]
    usb.ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
    files=usb.bench_files()
    files={key:value for key,value in files.items() if key.startswith('i30-aare-client')}
    if name=='lc':
        from oasis50_mix import Dual
        class Playback(Dual,Rendered):
            pass
        guest=Playback(dll,files,AudioMonitor(image))
        guest.mount_audio()
    else:
        guest=Direct(dll,files,AudioMonitor(image))
    assert sha256(dll.read_bytes()).hexdigest()==pins[dll]
    return guest


class ObservedLink:
    def __init__(self,link,wire):
        self.link=link
        self.wire=wire
        self.write=link.write
        self.close=link.close

    def read(self,*args,**kw):
        data=self.link.read(*args,**kw)
        self.wire.feed(data)
        return data


def main():
    if not __debug__ or len(sys.argv)!=3 or sys.argv[1] not in ('--preflight','--samsung'):
        raise ValueError('choose --preflight/--samsung and a pinned profile')
    g=prepare(sys.argv[2])
    print('ARM preflight',sys.argv[2],flush=True)
    if sys.argv[1]=='--preflight':return
    backend=usb.PyUsb(usb.libusb_path())
    g.link=ObservedLink(usb.acquire(backend,'1-1',True),g.monitor.wire)
    try:
        g.started=monotonic()
        g.attach()
        if isinstance(g,Rendered):
            g.detach_audio()
            print('PCM blocks, nonzero, peak commit',g.blocks,g.nonzero,g.lc.high)
        assert g.run(g.entry,(BASE,0,0))==1
        assert not (g.allocations or g.transfers or g.loaded or g.local_open or g.reserved)
        print('released',g.retired,g.error,g.peak_total,flush=True)
    finally:
        g.link.close()
        print('ARM ms frames',g.GetTickCount(),g.projected)
        print('counts',dict(g.monitor.stats))
        print('headers',dict(g.monitor.wire.counts),g.monitor.wire.failed)
        print('stages',[k for k in ('authenticated service discovery','could not receive','rejected','GOODBYE','deadline','cancelled','released the display') if any(k in m for m in g.debug)])
        g.monitor.finish()


if __name__=='__main__':main()
