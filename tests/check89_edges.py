"""Observe the unmodified retire89 producer and worker in the closed PC bench."""
from hashlib import sha256
from struct import unpack_from
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0 as R

PRODUCER='8145a43d3bd4f558be188af150d43381ac17d6fa3f33c2595f5d8a6b0373ee36'
WORKER='baf643151b7279b7d105fcd206ac05fa937ca0d6accea519e7f2e22a398627d8'
SITES=(0xe6d4,0xe6d8,0x8dcc,0x8e58)


def verified(pe):
    if not __debug__:raise ValueError('checks required')
    img=pe.get_memory_mapped_image()
    for a,b,expected in ((0xe638,0xe6dc,PRODUCER),(0x8db4,0x8e64,WORKER)):
        if sha256(img[a:b]).hexdigest()!=expected:raise ValueError('retire89 code changed')
    for pc,ordinal in ((0x1020,494),(0x1040,497)):
        # coredll EventModify and WaitForSingleObject. Both SetEvent calls
        # use code 3; Wait waits on ready and not on a different job handle.
        if (img[pc:pc+12]!=bytes.fromhex('04c09fe500c09ce51cff2fe1') or
                not any(m.dll.lower()==b'coredll.dll' and x.ordinal==ordinal and
                        x.address==unpack_from('<I',img,pc+12)[0]
                        for m in pe.DIRECTORY_ENTRY_IMPORT for x in m.imports)):
            raise ValueError('unexpected event target')
    return {pc:img[pc:pc+4] for pc in SITES}


class Edges:
    def __init__(self,pe,stages):
        self.words=verified(pe)
        self.stages=stages
        self.slot=None
        self.bound=False
        self.timeouts=0
        self.hits=[0]*4

    def install(self,cpu,base,read):
        if self.bound or base<=0 or base&4095:raise ValueError('duplicate or invalid binding')
        def probe(uc,pc,size,user):
            rva=pc-base
            # Verify bytes on execution only. Do not fault in cold guest pages.
            if uc is not cpu or size!=4 or read(pc,4)!=self.words[rva]:
                raise ValueError('worker mapping changed')
            which=SITES.index(rva)
            reg=lambda i:uc.reg_read(R+i)
            result=reg(0)
            if which==0:
                assert self.slot is None and result and reg(1)==3
                self.slot=unpack_from('<I',read(reg(9)+0x20,4))[0]
                self.stages.add(110,4,self.slot,reg(6))
            elif which==1:
                assert self.slot is not None and result
                self.stages.add(111,4,self.slot,1)
                self.slot=None
            elif which==2:
                if result==258:
                    self.timeouts+=1
                    return
                assert result==0
                self.stages.add(112,4,0,0)
            else:
                assert result
                self.stages.add(113,4,0,0)
            self.hits[which]+=1
        for rva in SITES:
            va=base+rva
            cpu.hook_add(UC_HOOK_CODE,probe,begin=va,end=va)
            cpu.ctl_remove_cache(va,va+4)
        self.bound=True

    def finish(self):
        n,r,w,d=self.hits
        assert self.bound and self.slot is None and n==r==d==66 and w in (66,67)
        return dict(producer=PRODUCER,worker=WORKER,hits=self.hits,wait_timeouts=self.timeouts)
