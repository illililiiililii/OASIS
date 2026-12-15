"""ARM-only AA to VID_INIT failure to scalar PE I420 to UYVY. No DSP or WinCE guest."""
from hashlib import sha256
from pathlib import Path
import json
import os
import ssl
import sys
from verify_ff10 import BASE, DD, Native, OUT, Surface, ce, scalar, reference, test_identity

VARIANT = os.getenv('GD13MY_FALLBACK15', 'fallback15')
if VARIANT not in ('fallback15','fallback15g','guard16'):
    raise ValueError('Unexpected variant')
BUILD = OUT/VARIANT/'isolated-field-diagnostic-batch'
VID = 0x9007
CLAIM = 0x9006
ALLOC, INIT = 0x220800, 0x220808


def predictive():
    from fractions import Fraction
    import av
    import re
    codec=av.CodecContext.create('libx264','w')
    codec.width,codec.height,codec.pix_fmt=800,480,'yuv420p'
    codec.framerate,codec.time_base,codec.thread_count=30,Fraction(1,30),1
    codec.bit_rate=1500000
    codec.options={'preset':'ultrafast','tune':'zerolatency','profile':'baseline',
                   'x264-params':'keyint=30:scenecut=0:bframes=0:ref=1'}
    graph=av.filter.Graph()
    graph.add('testsrc2','size=800x480:rate=30').link_to(graph.add('buffersink'))
    graph.configure()
    packets=[]
    for i in range(12):
        frame=graph.pull()
        frame.pict_type=0
        packet,=codec.encode(frame)
        data=bytes(packet)
        units=[u for u in re.split(rb'\x00\x00\x00?\x01',data) if u]
        kinds={u[0]&31 for u in units}
        assert ({5,7,8}<=kinds if not i else kinds=={1}),kinds
        packets.append(data)
    assert not codec.encode(None)
    check=av.CodecContext.create('h264','r')
    check.thread_count=1
    shapes=[(int(f.pict_type),f.key_frame) for p in packets for f in check.decode(av.Packet(p))]
    assert shapes == [(1,True)] + [(2,False)]*11, shapes
    return packets


class Failure(Native):
    def CreateFileW(self, name, *args):
        if self.text(name) == 'VID1:':
            self.attempts += 1
            return VID
        return super().CreateFileW(name,*args)

    def DeviceIoControl(self,h,cmd,buf,n,status,width,written):
        assert h==VID and width==4 and written==0
        assert self.word(status)==0xffffffff
        self.requests.append(cmd)
        i=len(self.requests)-1
        assert cmd==(ALLOC,ALLOC,INIT)[i]
        if cmd==ALLOC:
            assert n==12 and self.word(buf+8)==(307200,768000)[i]
            # Tokens only. CPU must never touch these mappings after ambiguous INIT.
            self.put(buf,0x60000000+(i<<20))
            self.put(buf+4,0x70000000+(i<<20))
            self.put(status,0)
            return 1
        assert n==556 and self.word(buf)==6
        assert [self.word(buf+i) for i in (8,12,20,24,28)]==[800,480,800,480,1600]
        if self.mode=='status':
            self.put(status,1)
            return 1
        return 0

    def CloseHandle(self,h,*args):
        assert h not in (VID,CLAIM), 'Ambiguous INIT requires retaining the claim and mappings'
        return super().CloseHandle(h,*args)


class History(Failure):
    """Supply host-decoded pictures until the configured DECODE failure."""
    def StretchDIBits(self,*args):
        from unicorn.arm_const import UC_ARM_REG_SP
        bits=self.word(self.cpu.reg_read(UC_ARM_REG_SP)+20)
        self.gdi.append(sha256(self.cpu.mem_read(bits,800*480*4)).hexdigest())
        return super().StretchDIBits(*args)

    def DeviceIoControl(self,h,cmd,buf,n,status,width,written):
        import av
        from verify_ce_vid1_matrix import uyvy_bytes
        if cmd==ALLOC:
            return super().DeviceIoControl(h,cmd,buf,n,status,width,written)
        assert h==VID and n==556 and width==4 and written==0
        self.requests.append(cmd)
        if cmd==INIT:
            self.put(buf+0x74,1)
            self.put(status,0)
            return 1
        assert cmd==0x22080c and self.word(buf+0x74)==1
        idx=len(self.requests)-4
        assert 0<=idx<=self.reject_index
        assert self.word(buf+0x20)==0x60000000 and self.word(buf+0x2c)==0x60100000
        packet=bytes(self.cpu.mem_read(0x60000000,self.word(buf+0x28)))
        assert packet==self.au[idx]
        if idx==self.reject_index:
            self.mode='planar'
            return 0
        frame,=self.codec.decode(av.Packet(packet))
        pixels=uyvy_bytes(frame)
        self.synthetic.append(sha256(pixels).hexdigest())
        self.cpu.mem_write(0x60100000,pixels)
        self.put(buf+4,0)
        self.put(status,0)
        return 1


def history(files,peer,frames,refs_420,idx=2):
    from verify_ce_vid1_matrix import decoder
    refs=[]
    for selection in (b'S',b'X'):
        g=History(BUILD/'i30usb.dll',dict(files,**{'i30-aa-accel.opt':selection}),peer,frames,False,False)
        g.mode,g.hashes,g.cpu_frames,g.requests='vid',[],[],[]
        g.reject_index=idx
        g.gdi,g.synthetic,g.au,g.codec=[],[],frames,decoder()
        g.overlay=Surface(DD,BUILD)
        scalar(g.overlay.t.cpu)
        if VARIANT=='fallback15g':
            g.mount()
        else:
            scalar(g.cpu)
        g.cpu.mem_map(0x60000000,0x200000)
        g.on_frame=g.finish_frame
        g.attach()
        if VARIANT=='fallback15g':
            assert g.run(g.entry,(BASE,0,0))==1
        assert g.authenticated and g.closed_gracefully and g.input_bound and not g.task
        assert g.video_acks==len(frames)==g.projected and not g.allocations
        assert not g.overlay.t.objects and not g.loaded
        log=[s for s in g.debug if s.startswith(('FF10:','i30 DSP'))]
        if selection==b'S':
            assert not g.requests and not log and len(g.gdi)==len(frames)
            refs=g.gdi
        else:
            assert g.requests==[ALLOC,ALLOC,INIT]+[0x22080c]*(idx+1)
            assert g.hashes[:idx]==g.overlay.hashes[:idx]==g.synthetic and len(g.synthetic)==idx
            if VARIANT=='fallback15g' and idx<=4:
                assert not g.gdi and g.ff10_guard and g.word(g.ff10_guard)==0
                assert g.hashes[idx:]==[r[0] for r in refs_420[idx:]]
                assert g.overlay.hashes[idx:]==[r[1] for r in refs_420[idx:]]
                assert 'FF10: DD accepted I420' in log and 'FF10: closed' in log
            else:
                assert not g.ff10_guard and g.gdi==refs[idx:] and 'FF10: history to h264bsd' in log
            print(json.dumps(dict(mode='history',acks=g.video_acks,host_uyvy=len(g.synthetic),
                                  gdi_replay_equal=len(g.gdi),i420_equal=len(g.hashes)-idx,log=log)),flush=True)


def verify(mode,files,peer,frames,refs):
    if mode=='split':
        assert [frames[0][i]&31 for i in (4,31,38)]==[7,8,6]
        frames=[frames[0][:27],frames[0][27:35],frames[0][35:]]+frames[1:]
    g=Failure(BUILD/'i30usb.dll',files,peer,frames,False,False)
    g.mode,g.hashes,g.cpu_frames,g.requests=mode,[],[],[]
    g.overlay=Surface(DD,BUILD)
    scalar(g.overlay.t.cpu)
    g.on_frame=g.finish_frame
    g.mount()
    g.attach()
    assert g.run(g.entry,(BASE,0,0))==1
    log=[s for s in g.debug if s.startswith(('FF10:','i30 DSP'))]
    if VARIANT=='guard16':
        assert g.attempts==0 and not g.requests, (g.requests,log)
    else:
        assert g.attempts==1 and g.requests==[ALLOC,ALLOC,INIT], (g.requests,log)
    assert g.authenticated and g.closed_gracefully and g.input_bound and not g.task
    assert [e[:3] for e in g.touch_reports]==list(g.gesture)
    assert g.video_acks==len(g.cpu_frames)==len(frames)
    if g.revoke:
        refs=refs[:5]+refs[6:]
    assert g.projected==len(refs)
    assert g.hashes==[r[0] for r in refs] and g.overlay.hashes==[r[1] for r in refs]
    assert not g.overlay.t.objects and not g.allocations and not g.loaded
    assert g.ff10_guard and g.word(g.ff10_guard)==0
    expected = ('i30 DSP entering software fallback.' if VARIANT=='guard16' else
                'i30 DSP buffers quarantined. Entering software fallback.')
    assert log[0]==expected, log
    assert 'FF10: opened scalar' in log and 'FF10: DD accepted I420' in log and 'FF10: closed' in log
    if mode=='split':
        assert log.count('FF10: buffered params')==(2 if VARIANT=='guard16' else 1), log
    print(json.dumps(dict(mode=mode,acks=g.video_acks,shown=g.projected,peak=g.peak_bytes,log=log)),flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
    frames=[p for p,_ in ce.stress_frames(30,12,motion=True)]
    refs=reference(frames)
    gop=predictive()
    predictive_refs=reference(gop)
    for name,stream in [('initial',frames),('predictive',gop)]:
        print(name,sha256(b''.join(sha256(p).digest() for p in stream)).hexdigest(),flush=True)
    with test_identity(Path('C:/Program Files/Git/mingw64/bin/openssl.exe')) as (cert,key,peer):
        pem=cert.read_bytes()
        pin=sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
        files={'i30-aare.opt':b'1\n','i30-aare-ca.pem':pem,'i30-aare-client.pem':pem,
               'i30-aare-client-key.pem':key.read_bytes(),'i30-aare-peer-sha256.txt':pin+b'\r\n',
               'i30-aa-accel.opt':b'X'}
        cases = ('reject','split','revoke-planar','burst') if VARIANT=='guard16' else (
            'reject','status','split','revoke-planar','history','limit','overflow')
        for case in sys.argv[1:] or cases:
            if case in ('history','limit','overflow'):
                history(files,peer,gop,predictive_refs,{'history':2,'limit':4,'overflow':5}[case])
            elif case=='burst':
                verify(case,files,peer,gop*6,predictive_refs*6)
            elif case in ('reject','status','split','revoke-planar'):
                verify(case,files,peer,frames,refs)
            else:
                raise ValueError('Unknown case')
