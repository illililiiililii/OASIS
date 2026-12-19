"""Stock GDDTDMB surface busy path, no VID or virtual device access."""
from pathlib import Path
from struct import pack
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_R0
from oasis_dmb24 import Arm, checked, DMB

BASE=0x10000
OBJ, TAB, METHOD, STOP=0x10000000,0x10001000,0x10002000,0x10003000
BUSY=0x8876021c
FAIL=0x80004005

def trace(code, transient):
    # Only errors are supplied. Change the entry selection word after
    # the second call to check whether the retry loop revisits it.
    cpu=Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(BASE,0xc00000)
    cpu.mem_write(BASE,code)
    cpu.mem_map(OBJ,0x10000)
    for address,value in ((0xb1200c,OBJ),(OBJ,TAB),(TAB+0x1c,METHOD)):
        cpu.mem_write(address,pack('<I',value))
    calls=[]
    def surface(c,addr,size,unused):
        assert tuple(c.reg_read(UC_ARM_REG_R0+i) for i in range(3))==(OBJ,0,0)
        calls.append(c.reg_read(UC_ARM_REG_LR))
        if len(calls)==2:
            c.mem_write(0x79a918,pack('<I',1))
        c.reg_write(UC_ARM_REG_R0,FAIL if transient and len(calls)==4 else BUSY)
        c.reg_write(UC_ARM_REG_PC,calls[-1])
    cpu.hook_add(UC_HOOK_CODE,surface,begin=METHOD,end=METHOD)
    cpu.reg_write(UC_ARM_REG_SP,OBJ+0xff00)
    cpu.reg_write(UC_ARM_REG_LR,STOP)
    cpu.emu_start(0x57034,STOP,count=4096)
    end=cpu.reg_read(UC_ARM_REG_PC)
    print(len(calls),hex(end),hex(cpu.reg_read(UC_ARM_REG_R0)))
    assert calls[0]==0x57068 and set(calls[1:])=={0x570c4}
    if transient:
        assert len(calls)==4 and end==STOP and cpu.reg_read(UC_ARM_REG_R0)==FAIL
    else:
        assert len(calls)>100 and (0x5707c<=end<=0x570cc or end==METHOD)

if __name__=='__main__':
    if not __debug__:raise ValueError('need assertions')
    path=Path('D:/gd13my-h264-neon/build/dsp-frame-contract/GDDTDMB.exe')
    img=Arm(checked(path,DMB),BASE,{}).image
    for transient in (True,False):trace(img,transient)
