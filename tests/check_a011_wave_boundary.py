"""Passive R12 WaveOut submission receipts for the closed synthetic bench only."""
from hashlib import sha256
from struct import unpack,unpack_from

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2
from oasis50_audio import R12_MONITOR_RANGES

CALL=0x21128
SITE=bytes.fromhex('0a00a0e1141081e24880ffeb003058e20130a013')
DRAINED_CALL=0x212fc
DRAINED_SITE=bytes.fromhex('0a00a0e1141081e2d37fffeb003058e20130a013')
STUB=0x1250


def verify(pe,*,drained=False):
    if not __debug__:raise ValueError('strict observation required')
    image=pe.get_memory_mapped_image()
    if drained:
        # Only the exact laboratory text may move the call. Check the
        # unchanged argument and return instructions and the imported callee.
        from oasis50_audio import check_drained_trial
        check_drained_trial(pe,image)
        if image[DRAINED_CALL-8:DRAINED_CALL+12]!=DRAINED_SITE or image.count(DRAINED_SITE)!=1:
            raise ValueError('unexpected media submission site')
        return verified_call(pe,image,DRAINED_CALL)
    if (not __debug__ or pe.FILE_HEADER.Machine!=450 or
            sha256(image[0x1000:0x5600]).hexdigest()!=R12_MONITOR_RANGES[1] or
            image[CALL-8:CALL+12]!=SITE or image.count(SITE)!=1):
        raise ValueError('expected isolated R12 synthetic receiver')
    return verified_call(pe,image,CALL)


def verified_call(pe,image,call):
    # BL to the existing COREDLL waveOutWrite import. Never rebind the API.
    branch=unpack_from('<I',image,call)[0]
    entries=[i.address for m in pe.DIRECTORY_ENTRY_IMPORT if m.dll.lower()==b'coredll.dll'
             for i in m.imports if i.ordinal==387]
    if (branch>>24!=0xeb or call+8+4*((branch&0xffffff)-(1<<24))!=STUB or
            image[STUB:STUB+12]!=bytes.fromhex('04c09fe500c09ce51cff2fe1') or
            entries!=[unpack_from('<I',image,STUB+12)[0]]):
        raise ValueError('unexpected WaveOut call')
    return call,image[call-8:call+12]


def chunks(read,ptr,n):
    if ptr<=0 or ptr+n>(1<<32) or not 0<n<=3840:
        raise ValueError('invalid test buffer')
    while n:
        size=min(n,1024-ptr%1024)
        part=read(ptr,size)
        if part is None or len(part)!=size:raise ValueError('unmapped synthetic PCM')
        yield bytes(part)
        ptr+=size
        n-=size


class Boundary:
    def __init__(self,pe,clock,*,drained=False):
        self.call,self.site=verify(pe,drained=drained)
        self.clock=clock
        self.rows=[]
        self.pending=None
        self.bound=False

    def install(self,cpu,base,read):
        if self.bound or base<=0 or base%4096:raise ValueError('unexpected WaveOut binding')
        start=base+self.call
        def at_api(uc,addr,size,ctx):
            if uc is not cpu or size!=4 or read(start-8,len(self.site))!=self.site:
                raise ValueError('WaveOut site changed')
            if addr==start:
                if self.pending is not None or len(self.rows)>=512 or uc.reg_read(UC_ARM_REG_R2)!=32:
                    raise ValueError('unexpected synthetic WaveOut entry')
                header=uc.reg_read(UC_ARM_REG_R1)
                ptr,n=unpack('<II',b''.join(chunks(read,header,8)))
                if not n or n%4 or n>3840:raise ValueError('unexpected stereo block')
                data=b''.join(chunks(read,ptr,n))
                # Keep no samples, device addresses, handles or USB traffic.
                self.pending=dict(begin=self.clock(),frames=n//4,nonzero=any(data),
                                  sha256=sha256(data).hexdigest())
            else:
                if addr!=start+4 or self.pending is None:
                    raise ValueError('unpaired WaveOut return')
                self.rows.append(dict(self.pending,end=self.clock(),result=uc.reg_read(UC_ARM_REG_R0)))
                self.pending=None
        cpu.hook_add(UC_HOOK_CODE,at_api,begin=start,end=start+4)
        cpu.ctl_remove_cache(start,start+8)
        self.bound=True

    def finish(self):
        if not self.bound or not self.rows or self.pending is not None:
            raise ValueError('incomplete WaveOut trace')
        return self.rows
