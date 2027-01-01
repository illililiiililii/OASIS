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


def verify_r13(pe):
    from oasis50_audio import check_r13_lab
    image=pe.get_memory_mapped_image()
    check_r13_lab(pe,image)
    site=bytes.fromhex('0a00a0e1141081e22e80ffeb003058e20130a013')
    if image.count(site)!=1 or image[0x21188:0x2119c]!=site:
        raise ValueError('unexpected R13 WaveOut site')
    return verified_call(pe,image,0x21190)


def verify_attach(pe):
    from oasis50_audio import check_attach_lab
    image=pe.get_memory_mapped_image()
    check_attach_lab(pe,image)
    site=bytes.fromhex('0a00a0e1141081e2cc7fffeb003058e20130a013')
    if image.count(site)!=1 or image[0x21310:0x21324]!=site:
        raise ValueError('unexpected attach WaveOut site')
    return verified_call(pe,image,0x21318)


def verify_owned(pe):
    from oasis50_audio import check_owned_lab
    image=pe.get_memory_mapped_image()
    check_owned_lab(pe,image)
    site=bytes.fromhex('0a00a0e1141081e2b87fffeb003058e20130a013')
    if image.count(site)!=1 or image[0x21360:0x21374]!=site:
        raise ValueError('unexpected R14 WaveOut site')
    return verified_call(pe,image,0x21368)


class Boundary:
    def __init__(self,pe,clock,*,drained=False,r13=False,attach=False,owned=False):
        if owned and (not r13 or attach):raise ValueError('unexpected R14 composition')
        if attach and not r13:raise ValueError('isolated attach uses R13')
        if r13 and drained:raise ValueError('R13 excludes early submission')
        self.call,self.site=verify_owned(pe) if owned else verify_attach(pe) if attach else verify_r13(pe) if r13 else verify(pe,drained=drained)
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


def mix_intervals(record):
    """Pair complete loops with a single subsequent submission, including refusals."""
    indices=record['full_mix_indices']
    loops=record['full_mix_intervals']
    writes=record['wave_submissions']
    if (not __debug__ or len(indices)!=len(loops) or
            any(type(i) is not int or not 0<=i<len(writes) for i in indices) or
            indices!=sorted(set(indices))):
        raise ValueError('unpaired stereo block')
    last=0
    for i,(begin,end) in zip(indices,loops,strict=True):
        wave=writes[i]
        if (type(begin) is not int or type(end) is not int or
                not last<=begin<=end<=wave['begin']<=wave['end'] or wave['frames']!=960 or
                (i and writes[i-1]['end']>begin)):
            raise ValueError('invalid stereo interval')
        last=wave['end']
    return loops


class MixBoundary(Boundary):
    """Bound each complete stereo loop in the exact privately built receiver."""
    def __init__(self,pe,clock):
        image=pe.get_memory_mapped_image()
        from oasis50_audio import check_full_mix_trial
        check_full_mix_trial(pe,image)
        self.call,self.site=verified_call(pe,image,0x211f4)
        assert self.site==bytes.fromhex('0a00a0e1141081e21580ffeb003058e20130a013')
        self.clock=clock
        self.rows=[]
        self.pending=None
        self.bound=False
        self.blocks=[]
        self.intervals=[]

    def install(self,cpu,base,read):
        super().install(cpu,base,read)
        start=base+0x9030
        stop=base+0x90a4
        signature=bytes.fromhex('a4019fe5a4219fe5017081e2')
        done=bytes.fromhex('103e9ee5000053e398ffff1a')
        def enter(uc,addr,size,_):
            assert uc is cpu and size==4 and addr==start and self.pending is None
            assert read(start,len(signature))==signature
            assert len(self.blocks)==len(self.intervals)<512
            self.blocks.append(len(self.rows))
            self.entered=self.clock()
        def leave(uc,addr,size,_):
            assert uc is cpu and size==4 and addr==stop and self.pending is None
            assert read(stop,len(done))==done and len(self.blocks)==len(self.intervals)+1
            end=self.clock()
            assert self.entered<=end and self.blocks[-1]==len(self.rows)
            self.intervals.append([self.entered,end])
        cpu.hook_add(UC_HOOK_CODE,enter,begin=start,end=start)
        cpu.hook_add(UC_HOOK_CODE,leave,begin=stop,end=stop)
        cpu.ctl_remove_cache(start,stop+4)

    def finish(self):
        rows=super().finish()
        if len(self.blocks)!=len(self.intervals):
            raise ValueError('unfinished stereo block')
        return rows


class WaveOnly(MixBoundary):
    """Use the identical validated receiver and WaveOut site without loop hooks."""
    install=Boundary.install
