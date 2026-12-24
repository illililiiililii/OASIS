"""Run .061 camera start and completed-descriptor readback on isolated ARM RAM."""
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_R0
from verify_gd13my_cam13 import BASE, OBJ, API, read_members, inspect_rom, module_details
from verify_gd13my_dsp_mapping import run


def check(directory):
    if not __debug__:
        raise ValueError('requires assertions')
    streams = read_members((directory/'BSP.hdr').read_bytes(), (directory/'BSP.spd.000').read_bytes())
    kernel, = (raw for _,_,raw,e,_ in streams if e['name']=='kernel')
    assert sha256(kernel).hexdigest()=='272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
    rom,reader = inspect_rom(kernel,include_reader=True)
    entry, = (x for x in rom['contents'] if x['name'].lower()=='camera.dll')
    s = module_details(entry,reader)['sections'][0]
    code = reader(int(s['stored_va'],16),s['stored_bytes'])[0]
    assert sha256(code).hexdigest()=='853b2cb10ed5d01befbdccb6908220fa5a026dbd16e81b66a8fd423cfd20a016'
    cpu = Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(BASE+0x1000,0x5000)
    cpu.mem_write(BASE+0x1000,code)
    cpu.mem_map(OBJ,65536)
    writes = []
    cpu.hook_add(UC_HOOK_MEM_WRITE, lambda c,t,a,n,v,u: writes.append((a-API,n,v)),
                 begin=API, end=API+0xff)
    def put(a,v):
        cpu.mem_write(a,pack('<I',v))
    def get(a):
        return unpack('<I',cpu.mem_read(a,4))[0]

    for off,val in ((0,API+512),(12,API),(0x94,576),(0x70,1440),(0xa4,0x84177000)):
        put(OBJ+off,val)
    cpu.reg_write(UC_ARM_REG_R0+4,OBJ)
    run(cpu,BASE+0x47e8,BASE+0x48cc)
    assert writes==[(0x2c,4,0x84177000),(4,4,1)]
    assert [get(OBJ+0xc4+12*i) for i in range(4)]==[0x84177000+i*829440 for i in range(4)]
    # No notification: no completed descriptor. Then supply a synthetic slot 3
    # notification to distinguish consumer arithmetic from actual ISP programming.
    run(cpu,BASE+0x444c,OBJ+0x3000,OBJ)
    assert cpu.reg_read(UC_ARM_REG_R0)==0xffffffff
    put(OBJ+0xac,1)
    put(OBJ+0xc8+3*12,1)
    put(OBJ+0xcc+3*12,17)
    run(cpu,BASE+0x444c,OBJ+0x3000,OBJ)
    assert cpu.reg_read(UC_ARM_REG_R0)==0 and get(OBJ+0xb0)==3
    cpu.reg_write(UC_ARM_REG_R0+6,OBJ)
    cpu.reg_write(UC_ARM_REG_R0+7,OBJ+4096)
    cpu.reg_write(UC_ARM_REG_R0+8,40)
    run(cpu,BASE+0x29f4,BASE+0x2a34)
    assert (get(OBJ+4104),get(OBJ+4108))==(3*829440,17)
    assert len(writes)==2
    print('CCDC start: slot 0 only. Synthetic slot 3 completion reports offset',get(OBJ+4104))


if __name__=='__main__':
    import sys
    check(Path(sys.argv[1]))
