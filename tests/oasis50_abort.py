"""A32 access decoding against actual Unicorn transfers. No guest patches."""
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UC_MEM_WRITE
from gd13my_arm import RM, data_access


def check(op, address, offset=8):
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(0x1000,0x5000)
    cpu.mem_write(0x1000,op.to_bytes(4,'little'))
    cpu.reg_write(RM[2],address)
    cpu.reg_write(RM[3],offset)
    seen=[]
    def observe(cpu,kind,addr,size,value,user):
        seen.extend((a,kind==UC_MEM_WRITE) for a in range(addr,addr+size,4))
    cpu.hook_add(UC_HOOK_MEM_READ|UC_HOOK_MEM_WRITE,observe)
    addresses,write=data_access(cpu,0x1000,op)
    cpu.emu_start(0x1000,0x1004,count=1)
    assert seen==[(a,write) for a in addresses],(hex(op),seen,addresses,write)
    return seen


if __name__=='__main__':
    assert check(0xe1e200f8,0x2ff8)==[(0x3000,True),(0x3004,True)]
    for op in (0xe1e200f8,0xe1e200d8,0xe14200f8,0xe14200d8,
               0xe0c200f8,0xe0c200d8,0xe18200f3,0xe18200d3,
               0xe1c200b8,0xe1d200b8,0xe1d200d8,0xe1d200f8):
        check(op,0x3000)
    assert data_access(type('CPU',(),{'reg_read':lambda *a:0x3000})(),0,0xe1e210f8)==((),False)
    print('A32 transfer direction, addresses, writeback and invalid pair OK')
