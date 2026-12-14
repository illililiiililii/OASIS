"""Offline .061 extent scan with memory-backed FAT and matched host instrumentation."""
from contextlib import redirect_stdout
from io import StringIO
from statistics import median
from struct import pack, unpack_from
from time import perf_counter
import json
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP
from verify_av8 import Arm, Path, app_files, fat, sha256
from av9_rb_only import SOURCE, DEST, FAT, SIZE, BASES, lengths


def setup(root):
    app, = (data for path,data in app_files((root/'APP.hdr').read_bytes(),(root/'APP.spd.000').read_bytes())
            if Path(path).stem.lower()=='gddmedia')
    vm = Arm(app)
    with redirect_stdout(StringIO()):
        fat(vm,root)
    # New isolated Unicorn lab only. Extract just the driver routines under
    # test. Use a RAM lookup double for the page cache and no-op lock APIs.
    cpu = Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(0xc02c1000,0x14000)
    for a,b in ((0xc02c1000,0xc02cf540),(0xc02cf560,0xc02d3fcc)):
        cpu.mem_write(a,bytes(vm.cpu.mem_read(a,b-a)))
    cpu.mem_map(0x500000,0x300000)
    cpu.mem_write(0x510000,bytes(vm.cpu.mem_read(0x510000,0x50000)))
    cpu.mem_map(0x1000000,0x300000)
    # r1 is the byte offset. *r3 = 0x1000000 + r1. Return zero.
    cpu.mem_write(0xc02cf540,pack('<4I',0xe2810401,0xe5830000,0xe3a00000,0xe12fff1e))
    for addr in (0xc02d3fcc,0xc02d3fdc,0x570000):
        cpu.mem_write(addr,pack('<2I',0xe3a00000,0xe12fff1e))
    for addr,value in ((0x520030,9),(0x520034,512),(0x520068,8)):
        cpu.mem_write(addr,pack('<I',value))
    return cpu


def scan(cpu,seq,runs):
    obj = 0x510000
    i = 0
    for length in runs:
        cpu.mem_write(obj+0x28,bytes(256))
        for offset,value in ((0x34,seq[i]),(0x38,1),(0x28,512)):
            cpu.mem_write(obj+offset,pack('<I',value))
        cpu.reg_write(UC_ARM_REG_R0,obj)
        cpu.reg_write(UC_ARM_REG_LR,0x580000)
        cpu.reg_write(UC_ARM_REG_SP,0x760000)
        cpu.emu_start(0xc02ce8f0,0x580000,timeout=30000000)
        assert cpu.reg_read(UC_ARM_REG_PC)==0x580000 and not cpu.reg_read(UC_ARM_REG_R0), (hex(cpu.reg_read(UC_ARM_REG_PC)),cpu.reg_read(UC_ARM_REG_R0),i,cpu.mem_read(obj+0x28,28).hex())
        assert unpack_from('<I',cpu.mem_read(obj+0x38,4))[0]==length
        assert unpack_from('<I',cpu.mem_read(obj+0x28,4))[0]==512*(length+int(i+length<len(seq)))
        i += length
    assert i==len(seq)


def window(cpu,starts,sizes):
    # Keep the actual extent object across calls, including the terminal slot.
    obj = 0x510000
    cpu.mem_write(obj+0x20,bytes(256))
    for offset,value in ((0x34,starts[0]),(0x38,1),(0x28,512)):
        cpu.mem_write(obj+offset,pack('<I',value))
    for _ in sizes:
        cpu.reg_write(UC_ARM_REG_R0,obj)
        cpu.reg_write(UC_ARM_REG_LR,0x580000)
        cpu.reg_write(UC_ARM_REG_SP,0x760000)
        cpu.emu_start(0xc02ce8f0,0x580000,timeout=30000000)
        assert cpu.reg_read(UC_ARM_REG_PC)==0x580000 and not cpu.reg_read(UC_ARM_REG_R0)
    state = cpu.mem_read(obj+0x18,108)
    lo,hi,index = unpack_from('<QQL',state,8)
    pairs = [unpack_from('<II',state,28+8*i) for i in range(index+1)]
    assert index==min(9,len(starts)) and pairs[-1][1]==0
    assert pairs[:-1]==list(zip(starts,sizes))[-9:]
    assert lo==512*sum(sizes[:-9]) and hi==512*sum(sizes)
    return [lo,hi,index]


def bench(cpu,path,pin):
    data = path.read_bytes()
    assert sha256(data).hexdigest()==pin
    table = data[FAT:FAT+SIZE]
    cpu.mem_write(0x1000000,table)
    chain = []
    c = 337231
    for _ in range(152767):
        chain.append(c)
        c = unpack_from('<I',table,c*4)[0]&0xfffffff
    assert c>=0xffffff8 and len(set(chain))==len(chain)
    out = dict(name=path.name,runs=lengths(chain))
    scan(cpu,chain,out["runs"])
    def count(*_):
        nonlocal hits
        hits+=1
    for mode in ['plain','counted','plain_again']:
        hits = 0
        if mode=='counted':
            hook = cpu.hook_add(UC_HOOK_CODE,count,begin=0xc02c1000,end=0xc02d4fff)
        cpu.ctl_flush_tb()
        times = []
        for _ in range(1 if mode=='counted' else 5):
            start = perf_counter()
            scan(cpu,chain,out["runs"])
            times.append(perf_counter()-start)
        out[mode] = round(median(times),6)
        if mode=='counted':
            cpu.hook_del(hook)
            assert hits > 10000000
            out['driver_hook_hits']=hits
    starts=[chain[sum(out['runs'][:i])] for i in range(len(out['runs']))]
    out['window']=window(cpu,starts,out['runs'])
    print(json.dumps(out),flush=True)


if __name__=='__main__':
    import sys
    if not __debug__:
        raise ValueError('Assertions required')
    cpu = setup(Path(sys.argv[1]))
    for nr in (8,9,10,11,17):
        starts=list(range(20,20+nr*3,3))
        for i,c in enumerate(starts):
            cpu.mem_write(0x1000000+4*c,pack('<II',c+1,c+3 if i+1<nr else 0xfffffff))
        print(json.dumps(dict(synthetic=nr,window=window(cpu,starts,[2]*nr))),flush=True)
    bench(cpu,SOURCE,BASES[0][1])
    bench(cpu,DEST/'rb-only.img','790fe7e5d2ce2e080005c96d3fc609fbdd20e1a9ff4ea0d34e771605d3d04cd0')
