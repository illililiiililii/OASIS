"""Run only .061 descriptor setup, with synthetic RAM and two virtual DMA ports."""
from hashlib import sha256
import json
from struct import pack, unpack
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R4, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_PC
from accel_inventory import xip, calls, tables
from gd13my_mmio import OmapSdMa
from gd13my_recovery_preflight import ROM_SHA256
from oasis26_oem import BUILD
from phase1_rom import inspect_rom


def descriptors():
    raw = (BUILD.parent/'firmware/extracted/GD13MY/BSP/0002dfc7_kernel').read_bytes()
    if sha256(raw).hexdigest() != ROM_SHA256:
        raise ValueError('unknown .061 ROM')
    toc, read = inspect_rom(raw, include_reader=True)
    mods = {r['name'].lower():r for r in toc['contents'] if r['kind']=='module'}
    base, parts, dirs = xip(mods['saf7730wav.dll'], read)
    code = parts[0][1]
    assert sha256(code).hexdigest()=='7a8a06127e5dcd687520f4183c8d07e3898e30b213946502dee7018871b84c67'
    imports=tables(parts,dirs)[1]
    edges, thunks=calls(parts,base,imports)
    ddk=tables(*xip(mods['ceddk.dll'], read)[1:])[0]
    for source,target,name in [(0x78a8,0x93b0,'DmaEnableInterrupts'),(0x7988,0x93b0,'DmaEnableInterrupts'),
                               (0x8180,0x93f0,'DmaInterruptDone'),(0x82a4,0x93f0,'DmaInterruptDone')]:
        lib,ordinal=imports[thunks[target]]
        assert [source,target] in edges and lib.lower()=='ceddk.dll' and ddk[ordinal][1]==name
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(base,65536)
    cpu.mem_write(base+parts[0][0],code)
    obj=0x20000
    cpu.mem_map(obj,65536)
    def put(at,x): cpu.mem_write(at,pack('<I',x))
    def get(at): return unpack('<I',cpu.mem_read(at,4))[0]
    put(obj+0xb4,0x81770000)
    put(obj+0xb8,0x31000000)
    result=[]
    for i,(start,stop) in enumerate(((0x78c8,0x7930),(0x79a8,0x7a18))):
        desc=obj+0x1000+i*256
        regs=obj+0x2000+i*256
        put(obj+0x158+i*4,desc)
        put(obj+0x178+i*4,0x41000000+i*4096)
        put(desc+0x14,regs)
        cpu.reg_write(UC_ARM_REG_R4,obj)
        # The preceding receive setup sets both callee-saved registers.
        cpu.emu_start(base+0x77ec,base+0x77f4,count=3)
        assert (cpu.reg_read(UC_ARM_REG_R9),cpu.reg_read(UC_ARM_REG_R10))==(0x1040,1)
        cpu.emu_start(base+start,base+stop,count=40)
        assert cpu.reg_read(UC_ARM_REG_PC)==base+stop
        words=[get(regs+j) for j in (0x14,0x18,0x1c,0x20)]
        assert words==[4160,1,0x81770000+i*0x4100,(0x48074008,0x49022008)[i]]
        assert get(regs+0x34)==words[2] and get(regs+0x38)==words[3]
        result.append(words)
    return result


def run(words,stop):
    start=words[0][2]
    halves=[bytes([i])*8320 for i in range(1,5)]
    data=b''.join(halves)
    dma=OmapSdMa(None,0,(lambda a,n:start<=a and a+n<=start+len(data),
                          lambda a,n:data[a-start:a-start+n],None))
    # Normalized time. Control and width supplied by the model, not captured.
    dma.playback_clock=(1,1)
    out={}
    aborted=[]
    dma.playback_abort=aborted.append
    dma.playback_sink=lambda port,pcm:out.setdefault(port,[]).append(pcm)
    for i,w in enumerate(words):
        channel=dma.CHANNEL+dma.STRIDE*i
        for offset,value in zip((0x10,0x14,0x18,0x1c,0x20,0),(2,*w,0x0400105f|dma.ENABLE)):
            dma.write(channel+offset,4,value)
    dma.service_playback(0)
    dma.service_playback(2080)
    if stop is not None:
        dma.write(dma.CHANNEL+dma.STRIDE*stop,4,0)
    dma.service_playback(4160)
    assert aborted==([] if stop is None else [words[stop][3]])
    for i,w in enumerate(words):
        assert out[w[3]]==halves[2*i:2*i+(1 if stop==i else 2)]
    return [sum(map(len,out[w[3]])) for w in words]


if __name__=='__main__':
    if not __debug__: raise ValueError('assertions required')
    rows=descriptors()
    print(json.dumps(dict(descriptors=rows, virtual_bytes=[run(rows,s) for s in (None,0,1)],
                          physical_audio=False)))
