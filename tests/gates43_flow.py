"""PC-only, authenticated A009 ARM worker. Pace a controlled in-flight PCM tail."""
from hashlib import sha256
import json
import os
from pathlib import Path
import ssl
import struct
import sys
from time import perf_counter, sleep
from unicorn import UC_HOOK_CODE
from oasis32_linked import Mixed, ce, test_identity
from oasis40_package import FOLLOW_ROOT

PIN='98bca76aa1b525da506285bdd2c168aac682c7228416a88697d1ee4886ca4d04'
N=405


class Drain(Mixed):
    live=False
    words=0
    waits=0
    sent=0
    reads=0
    owner_timeout_us=240_000_000

    def mark(self,event,ch,code,n=0):
        self.rows.append([event,ch,code,n,round(perf_counter()-self.start,6),self.ms-self.origin,
                          self.reads,len(self.pending),self.words])

    def instrument(self):
        from ctypes import CDLL, byref, c_size_t, c_uint64
        from unicorn.unicorn_py3.unicorn import uclib
        path=FOLLOW_ROOT.parent/'accel9-ce/count9.dll'
        assert sha256(path.read_bytes()).hexdigest()=='f7b099de8755fc8e3783db10632daeba6be2e766aeca116c3e470f22099c3910'
        self.lib=CDLL(str(path))
        self.slot_bytes=c_uint64()
        handle=c_size_t()
        status=uclib.uc_hook_add(self.cpu._uch,byref(handle),UC_HOOK_CODE,self.lib.count9,
                                 byref(self.slot_bytes),c_uint64(self.base),
                                 c_uint64(self.base+self.pe.OPTIONAL_HEADER.SizeOfImage-1))
        assert status==0

    def send_video(self,index):
        if index!=1:
            return super().send_video(index)
        self.before=self.stats['h264bsdDecode_calls']
        self.baseline=len(self.accepted)
        self.credit_base=len(self.credits)
        self.rows=[]
        self.camera_active=True
        self.origin=self.ms
        self.start=perf_counter()
        self.live=True
        self.mark('rear',0,0)
        self.service_frame(bytes([128,2]),6)

    def WaitForSingleObject(self,*args):
        if self.live:self.waits+=1
        return super().WaitForSingleObject(*args)

    def bulk(self,pipe,callback,context,flag,size,data,pa):
        if self.live and flag&128:
            self.reads+=1
            if not self.pending and self.sent<N:
                due=self.sent*8192/192000/self.rate if self.rate else 0
                wait=due-(perf_counter()-self.start)
                if wait>0:sleep(wait)
                self.ms=max(self.ms,self.origin+int((perf_counter()-self.start)*1000))
                self.sent+=1
                if hasattr(self,"slot_bytes"):
                    self.words=self.slot_bytes.value//4
                self.mark('in',4,0,self.sent)
                self.service_frame(bytes(10)+struct.pack('<hh',self.sent,-self.sent)*2048,4)
                if self.sent==32 and self.rate:
                    self.mark('in',3,0)
                    super().send_video(1)
                if self.sent%50==0:
                    self.mark('in',0,18)
                    self.service_frame(bytes([0,18,8,1]))
                if self.sent==N:
                    self.mark('in',4,32770)
                    self.service_frame(bytes([128,2]),4)
                    self.service_frame(bytes([0,11,8,123]))
        return super().bulk(pipe,callback,context,flag,size,data,pa)

    def dispatch_secure(self,ch,flags,message):
        if self.live:
            code=int.from_bytes(message[:2],'big')
            self.mark('out',ch,code,message[3] if len(message)>=4 else 0)
            if (ch,code)==(3,32772):print('video ACK, new decode calls',self.stats['h264bsdDecode_calls']-self.before,flush=True)
            if (ch,code) in [(0,19),(3,32776),(3,32772)]:
                return
            if not ch and message==bytes([0,12,8,123]):
                assert self.sent==N
                self.live=False
                self.requested=True
                return
        return super().dispatch_secure(ch,flags,message)


def run(rate,out):
    dll=FOLLOW_ROOT/'mixed-worker/i30usb.dll'
    assert sha256(dll.read_bytes()).hexdigest()==PIN
    frames=[f for f,_ in ce.stress_frames(30,12,motion=True)]
    with test_identity(Path('C:/Program Files/Git/usr/bin/openssl.exe')) as (cert,key,peer):
        pem=cert.read_bytes()
        digest=sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
        files={'i30-aare-ca.pem':pem,'i30-aare-client.pem':pem,
               'i30-aare-client-key.pem':key.read_bytes(),'i30-aare-peer-sha256.txt':digest}
        g=Drain(dll,files,peer,frames,False,False)
        g.slot_count=4
        g.user_exit=True
        g.rate=rate
        if N==12:g.instrument()
        g.music=struct.pack('<hh',20000,-20000)*960
        g.guide=struct.pack('<h',6000)*320
        try:
            g.attach()
        finally:
            rows=getattr(g,'rows',[])
            print(rate,g.sent,g.projected,len(g.accepted),g.credits[-5:],rows[-3:],g.debug[-3:],flush=True)
        assert g.authenticated and g.replied and g.retired and not g.allocations
        assert g.sent==N and g.baseline==len(g.accepted) and g.projected==1
        assert not g.wave_opened and not g.wave_slots and not g.credits[g.credit_base:]
        if not rate:assert g.before==g.stats['h264bsdDecode_calls']
        if rate:assert sum(r[1:3]==[3,32772] for r in rows)==1
        print('wait_polls',g.waits,'additional_decodes',g.stats['h264bsdDecode_calls']-g.before,flush=True)
        if N==12:assert g.words>0
        (out/(str(rate)+'.json')).write_text(json.dumps(rows))


if __name__=='__main__':
    if not __debug__:raise ValueError()
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
    out=Path(sys.argv[1])
    out.mkdir()
    if sys.argv[2:]==['--slots']:N=12
    modes={(): (1,.5,.25),('--capacity',):(0,),('--slots',):(0,),('--ack',):(1,)}
    for rate in modes[tuple(sys.argv[2:])]:
        run(rate,out)
