"""OASIS ARM PE staging tests. No physical USB, device or CE guest."""
from hashlib import sha256
import json
import os
from pathlib import Path
import ssl
from struct import pack,unpack
import sys
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_LR,UC_ARM_REG_PC,UC_ARM_REG_SP
import pefile
from build_ff16 import OUT
import verify_ff10 as old

MODE='fallback15g'
BIN='isolated-field-diagnostic-batch'
BASE=old.OUT/MODE/BIN
TRIAL=OUT/MODE/BIN
SOURCE=0x41000000
DST=0x42000000
PARAM=0x43000000
END=PARAM+0x1000
N=576000


class Copy:
    def __init__(self,folder):
        raw=(folder/'i30usb.dll').read_bytes()
        abi=json.loads((folder/'abi.json').read_text())['i30usb.dll']
        self.digest=sha256(raw).hexdigest()
        assert abi['sha256']==self.digest
        if folder==BASE:
            assert self.digest=='31cf3722e8bf4d77711be386453aa798d8b7864fe11944c781fc2fddc9776167'
        with pefile.PE(data=raw) as pe:
            u=self.cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
            old.scalar(u)
            base=pe.OPTIONAL_HEADER.ImageBase
            u.mem_map(base,pe.OPTIONAL_HEADER.SizeOfImage)
            u.mem_write(base,bytes(pe.get_memory_mapped_image()))
            self.entry=base+abi['video_function_rvas']['ff10_copy']
        u.mem_map(SOURCE,0x600000)
        u.mem_map(DST,0x100000)
        u.mem_map(PARAM,0x10000)

    def copy(self,planes,dst,count):
        u=self.cpu
        u.mem_write(PARAM,pack('<8I',*planes))
        u.mem_write(DST,b'\xa6'*(N+128))
        u.reg_write(UC_ARM_REG_R0,dst)
        u.reg_write(UC_ARM_REG_R1,PARAM)
        u.reg_write(UC_ARM_REG_SP,PARAM+0xf000)
        u.reg_write(UC_ARM_REG_LR,END)
        instructions=0
        def step(cpu,address,size,user):
            nonlocal instructions
            assert size==4
            instructions+=1
        if count:
            handle=u.hook_add(UC_HOOK_CODE,step)
        u.ctl_flush_tb()
        u.emu_start(self.entry,END,count=4000000)
        if count:
            u.hook_del(handle)
        assert u.reg_read(UC_ARM_REG_PC)==END
        return u.reg_read(UC_ARM_REG_R0),instructions,bytes(u.mem_read(DST,N+128))


def compare():
    ref,trial=Copy(BASE),Copy(TRIAL)
    print('SHA256',ref.digest,trial.digest,flush=True)
    for k,(strides,unaligned) in enumerate([((800,400,400),0),((832,416,416),0),
                  ((4096,4096,4096),0),((801,401,409),0),((864,448,448),1)]):
        sources=[SOURCE+0x200000*i+unaligned for i in range(3)]
        params=[800,480,*sources,*strides]
        dst=DST+32+unaligned
        expected=bytearray()
        for i,(ptr,pitch) in enumerate(zip(sources,strides)):
            w,h=(400,240) if i else (800,480)
            a=bytes((j*17+i*51+j//257)&255 for j in range(pitch*h))
            for g in (ref,trial):
                g.cpu.mem_write(ptr,a)
            for row in range(h):
                expected.extend(a[row*pitch:row*pitch+w])
        counts=[]
        for g in (ref,trial):
            ok,cnt,out=g.copy(params,dst,k<2)
            assert ok==1 and out==b'\xa6'*(dst-DST)+expected+b'\xa6'*(128-(dst-DST))
            counts.append(cnt)
        if k<2:
            assert counts[0]>counts[1]>0
            print(strides,counts,round(100*(1-counts[1]/counts[0]),2),flush=True)
        if not k:
            for i,value in [(0,798),(1,479),(2,0),(3,0xfffffff0),(4,dst+4),
                            (5,799),(6,4097),(7,399)]:
                bad=params.copy()
                bad[i]=value
                ok,_,out=trial.copy(bad,dst,False)
                assert not ok and out==b'\xa6'*len(out)
            for bad in (0,0xfffffff0):
                assert not trial.copy(params,bad,False)[0]
    print('5 padded/aligned/unaligned cases and 10 faults passed')


def bench(f,files,peer,gop,refs):
    from statistics import mean
    for folder in (BASE,TRIAL, TRIAL,BASE, BASE,TRIAL):
        g=f.Failure(folder/'i30usb.dll',files,peer,gop,False,False)
        abi=json.loads((folder/'abi.json').read_text())['i30usb.dll']
        addr=g.base+abi['video_function_rvas']['ff10_copy']
        pitches=[]
        def probe(cpu,address,size,user):
            dst=cpu.reg_read(UC_ARM_REG_R0)
            meta=unpack('<8I',cpu.mem_read(cpu.reg_read(UC_ARM_REG_R1),32))
            pitches.append((*meta[5:],(dst|meta[2]|meta[3]|meta[4])&3))
        g.mode,g.hashes,g.cpu_frames,g.requests='reject',[],[],[]
        g.overlay=f.Surface(f.DD,folder)
        f.scalar(g.overlay.t.cpu)
        g.on_frame=g.finish_frame
        g.mount()
        g.cpu.hook_add(UC_HOOK_CODE,probe,begin=addr,end=addr)
        g.attach()
        assert g.run(g.entry,(f.BASE,0,0))==1
        assert g.requests==[f.ALLOC,f.ALLOC,f.INIT]
        assert g.authenticated and g.closed_gracefully and g.input_bound and not g.task
        assert [e[:3] for e in g.touch_reports]==list(g.gesture)
        assert len(pitches)==g.projected==len(gop)==len(g.cpu_frames)==g.video_acks
        assert list(zip(g.hashes,g.overlay.hashes))==refs and len(g.overlay.hashes)==len(g.hashes)==len(gop)
        assert not g.overlay.t.objects and not g.allocations and not g.loaded
        assert g.ff10_guard and g.word(g.ff10_guard)==0
        print(json.dumps(dict(trial=folder==TRIAL,pitch_alignment=sorted(set(pitches)),
                              acks=g.video_acks,ack_ms=round(mean(g.frame_times),3),
                              process_ms=round(mean(g.cpu_frames)/1e6,3),peak=g.peak_bytes)),
              flush=True)


def integration(cases):
    os.environ['GD13MY_FALLBACK15']=MODE
    import verify_fallback15 as f
    f.BUILD=TRIAL
    f.ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
    gop=f.predictive()
    refs=f.reference(gop)
    with f.test_identity(Path('C:/Program Files/Git/mingw64/bin/openssl.exe')) as (cert,key,peer):
        pem=cert.read_bytes()
        pin=sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
        files={'i30-aare.opt':b'1\n','i30-aare-ca.pem':pem,'i30-aare-client.pem':pem,
               'i30-aare-client-key.pem':key.read_bytes(),'i30-aare-peer-sha256.txt':pin+b'\r\n',
               'i30-aa-accel.opt':b'X'}
        for case in cases:
            if case=='planar':
                planar=dict(files,**{'i30-aa-accel.opt':b'D'})
                digests={}
                for label in ('planar','revoke-planar','bad-first','no-provider','gdi-control'):
                    digests[label]=old.run(OUT/'planar'/BIN,label,peer,planar,gop,refs)
                assert digests['no-provider']==digests['gdi-control']!=sha256().hexdigest()
                print('GDI match',digests['no-provider'])
            elif case=='bench':
                bench(f,files,peer,gop,refs)
            elif case=='history':
                f.history(files,peer,gop,refs,idx=4)
            elif case in ('reject','revoke-planar','status'):
                f.verify(case,files,peer,gop,refs)
            else:
                raise ValueError(case)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    if sys.argv[1:]:
        integration(sys.argv[1:])
    else:
        compare()
