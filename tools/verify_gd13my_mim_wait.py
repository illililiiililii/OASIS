"""Observe stock .061 MIM_Write at its event wait. In-memory doubles only."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack_from

from unicorn import Uc, UC_MODE_ARM, UC_ARCH_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_R0, UC_ARM_REG_PC
from verify_gd13my_dsp_mapping import inspect_rom, module_details, read_members

BASE = 0xc0930000


def probe(directory):
    streams = read_members((directory/'BSP.hdr').read_bytes(), (directory/'BSP.spd.000').read_bytes())
    image, = (raw for _, _, raw, entry, _ in streams if entry['name'] == 'kernel')
    assert sha256(image).hexdigest() == '272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
    rom, read = inspect_rom(image, include_reader=True)
    def module(name):
        return module_details(next(r for r in rom['contents'] if r['name'].lower() == name), read)
    mim = module('omap2430_micommgr_cdp.dll')
    core = module('coredll.dll')
    names = {int(core['virtual_base'],16)+int(r['rva'],16): r['name'] for r in core['exports']}
    c = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    c.mem_map(BASE, 0x10000)
    c.mem_map(0x100000, 0x10000)
    for s in mim['sections']:
        c.mem_write(int(s['runtime_va'],16), read(int(s['stored_va'],16),s['stored_bytes'])[0])
    def get(p):
        return unpack_from('<I',c.mem_read(p,4))[0]
    def put(p,v):
        c.mem_write(p,pack('<I',v))
    for off, name in [(0x7a60,'WaitForSingleObject'),(0x7a10,'EnterCriticalSection'),(0x79f0,'LeaveCriticalSection')]:
        assert names[get(get(BASE+off+12))] == name
    obj, ctx, dev, buf = 0x100000,0x101000,0x102000,0x103000
    put(obj,ctx)
    put(obj+4,0x40000000)
    put(ctx,dev)
    put(dev+0x1e0,1)
    put(dev+0x3c,dev+0x400)
    put(dev+0x50,0x55)
    data = bytes.fromhex('d8044a00000000')
    c.mem_write(buf,data)
    locks, waits = [], []
    def stub(cpu, pc, size, offset):
        arg, b, n = [cpu.reg_read(UC_ARM_REG_R0+i) for i in range(3)]
        if offset == 0x7a10:
            locks.append(arg-dev)
        elif offset == 0x79f0:
            locks.remove(arg-dev)
        elif offset == 0x7d28:
            cpu.mem_write(arg, bytes(cpu.mem_read(b,n)))
        elif offset == 0x7a60:
            assert arg == 0x55
            waits.append((b,locks.copy()))
        cpu.reg_write(UC_ARM_REG_R0, 1000 if offset == 0x7b40 else 1)
        cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))
    for off in (0x7a10,0x79f0,0x7d28,0x7b40,0x7a60,0x7b30,0x79e0,0x25a4):
        c.hook_add(UC_HOOK_CODE,stub,off,begin=BASE+off,end=BASE+off)
    # Execute the initialization slice to read back the five original defaults.
    put(ctx+4,dev)
    c.reg_write(UC_ARM_REG_R0+5,ctx)
    c.emu_start(BASE+0x51b0,BASE+0x51e4,count=32)
    assert [get(dev+0x1cc+4*i) for i in range(5)] == [250,10,100,0,0]
    for port in (1,2):
        put(ctx+4,port)
        for multiplier,constant in ((0,0),(0,100),(10,100)):
            locks.clear()
            waits.clear()
            put(dev+0x1d8,multiplier)
            put(dev+0x1dc,constant)
            c.reg_write(UC_ARM_REG_SP,0x10f000)
            for i,x in enumerate((obj,buf,len(data))):
                c.reg_write(UC_ARM_REG_R0+i,x)
            c.emu_start(BASE+0x4e70,BASE+0x5028,count=1000)
            assert c.reg_read(UC_ARM_REG_PC)==BASE+0x5028
            outer=[0x80,0x58 if port==1 else 0x6c,0]
            assert waits==[(0,outer+[0x224]),(multiplier*len(data)+constant or 0xffffffff,outer)]
            p=get(dev+0x220)
            assert get(dev+0x21c)==len(data)+3 and c.mem_read(p+2,len(data))==data
            print(port,multiplier,constant,waits)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    if not __debug__:
        parser.error('Assertions required')
    probe(parser.parse_args().directory)
