"""Compare ARM packed copy including provider locks, ownership changes and padding."""
from hashlib import sha256
import json
import os
from pathlib import Path
from random import Random
from statistics import median
from struct import pack
from time import perf_counter_ns, thread_time_ns

import pefile
from build92_rows import compile_nav, ROOT
from verify_ce_ddraw_output import Chain, DirectDraw, CHAIN39, WINDOW, BACK, GEOMETRY, require_revocation

SOURCE=0x31000000
BASE=0x30000000
SURFACE=0x31200000
SIZE=768000
STRIDE=1600


class Provider:
    rom_evidence=Path(os.environ['GD13MY_HOME_EXPORTS'])

    def read_bytes(self):
        data=(ROOT/'build/oasis39-chain/i30ddraw.dll').read_bytes()
        assert sha256(data).hexdigest()==CHAIN39
        return data


class Window(Chain):
    def __init__(self,nav,entry):
        super().__init__(Provider())
        self.instruction_limit=0
        self.timeout_us=10000000
        with pefile.PE(data=nav) as pe:
            image=pe.get_memory_mapped_image(ImageBase=BASE)
        self.cpu.mem_map(BASE,(len(image)+4095)&~4095)
        self.cpu.mem_write(BASE,image)
        self.cpu.mem_map(SOURCE-4096,0x501000)
        self.cpu.mem_write(GEOMETRY,pack('<6I',800,480,0,0,800,480))
        self.width,self.height,self.pitch=800,480,STRIDE
        self.packer=BASE+entry

    def lock(self, instance, *args):
        from verify_ce_ddraw_output import OVERLAY
        assert instance==BACK and BACK in self.objects
        self.surface=SURFACE+0x100000*((self.index+1)%3)
        self.history.append(self.surface)
        return DirectDraw.lock(self,OVERLAY,*args)

    def draw(self):
        return self.run(self.exports['I30DdrawPresentStatus'],
                        (WINDOW,GEOMETRY,SOURCE,self.safety,0,self.packer))

    def check(self,raw):
        self.cpu.mem_write(SOURCE,raw)
        dst=SURFACE+0x100000*((self.index+1)%3)
        self.cpu.mem_write(dst-32,b'Z'*(SIZE+64))
        start=perf_counter_ns()
        cpu=thread_time_ns()
        result=self.draw()
        cost=thread_time_ns()-cpu
        wall=perf_counter_ns()-start
        assert result==1 and self.history[-1]==dst
        assert self.cpu.mem_read(dst-32,SIZE+64)==b'Z'*32+raw+b'Z'*32
        assert self.cpu.mem_read(SOURCE,SIZE)==raw
        return wall,cost

    def safety_checks(self):
        self.revoke_on_lock=True
        dst=SURFACE+0x100000*((self.index+1)%3)
        self.cpu.mem_write(dst-32,b'Z'*(SIZE+64))
        before=self.calls['unlock']
        assert self.draw()==0 and not self.objects
        assert self.calls['unlock']==before+1 and self.cpu.mem_read(dst-32,SIZE+64)==b'Z'*(SIZE+64)
        self.revoke_on_lock=False
        self.safe_to_present=True
        self.busy=True
        assert self.draw()==0 and not self.objects
        self.busy=False
        self.bad_pitch=True
        assert self.draw()==0xffffffff and not self.objects

    def bounds(self,raw):
        for src_offset,dst_offset,pitch,short in (
                (0,0,1600,1),(0,0,1599,0),(0,0,1604,0),(1,0,1600,0),
                (0,1,1600,0),(2,2,1600,0),(0,0,1600,0)):
            src,dst=SOURCE+src_offset,SURFACE+dst_offset
            span=pitch*479+1600
            self.cpu.mem_write(src,raw)
            self.cpu.mem_write(dst-32,b'Z'*(span+64))
            result=self.run(self.packer-self.base,(GEOMETRY,src,dst,span-short,pitch))
            assert result==int(not short and pitch>=1600)
            wanted=(b'Z'*(pitch-1600)).join(raw[i:i+1600] for i in range(0,SIZE,1600)) if result else b'Z'*span
            assert self.cpu.mem_read(dst-32,span+64)==b'Z'*32+wanted+b'Z'*32
            assert self.cpu.mem_read(src,SIZE)==raw


def compare():
    require_revocation(Provider().read_bytes(),Provider.rom_evidence)
    builds=[compile_nav(x) for x in (False,True)]
    windows=[Window(*a) for a in builds]
    rng=Random(92)
    raw=[rng.randbytes(SIZE) for _ in range(12)]
    for w in windows:
        w.bounds(raw[0])
        w.check(raw[-1])
    batches=[]
    for i in (0,1,1,0)*2:
        pairs=[windows[i].check(frame) for frame in raw]
        batches.append(dict(trial=bool(i),ms=[round(sum(v)/len(v)/1e6,5) for v in zip(*pairs)]))
    for w in windows:
        w.safety_checks()
    assert windows[0].history==windows[1].history
    return dict(provider=CHAIN39,builds=[dict(digest=sha256(data).hexdigest(),rva=rva,size=len(data)) for data,rva in builds],
                pictures_per_batch=len(raw),batches=batches,order=['wall','thread_cpu'],
                median_ms=[[median(row['ms'][j] for row in batches if row['trial']==trial)
                            for j in (0,1)] for trial in (False,True)])


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checked desktop required')
    print(json.dumps(compare(),indent=2,allow_nan=False))
