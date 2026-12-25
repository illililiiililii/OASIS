"""Run .061 ISP startup with disconnected register adapters, never host USB."""
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC
from gd13my_mmio import DisconnectedIsp1582
from oasis66_stock import module


def run(image, reset, bad_read):
    cpu=Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0,(len(image)+4095)&~4095)
    cpu.mem_write(0,bytes(image))
    state=int.from_bytes(image[0x27a8:0x27ac],'little')
    cpu.mem_map(state&~4095,8192)
    cpu.mem_map(0x200000,8192)
    cpu.reg_write(UC_ARM_REG_SP,0x201000)
    cpu.reg_write(UC_ARM_REG_LR,0x201100)
    cpu.reg_write(UC_ARM_REG_R0,reset)
    device=DisconnectedIsp1582()
    reads=[]
    writes=[]
    def intercept(u,pc,size,data):
        index=u.reg_read(UC_ARM_REG_R0)
        value=u.reg_read(UC_ARM_REG_R1)
        if pc==0x226c:
            writes.append((index,value))
            for j in range({12:2,120:2,16:1,20:4}[index]):
                device.write(2*(index+j),1,(value>>(8*j))&255)
        elif pc==0x1eb0:
            reads.append(index)
            n={112:3,120:2,20:4}[index]
            value=sum(device.read(2*(index+j),1)<<(8*j) for j in range(n))
            u.reg_write(UC_ARM_REG_R0,0 if bad_read and index==120 else value)
        elif pc==0xea84:
            u.mem_write(index,bytes(0x1d8))
        elif pc not in (0xe5ac,0xe50c):
            return
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
    cpu.hook_add(UC_HOOK_CODE,intercept)
    cpu.emu_start(0x269c,0x201100,count=200)
    if (cpu.reg_read(UC_ARM_REG_PC)!=0x201100 or reads!=[112,120,20] or
            writes!=([(12,16),(12,0)] if reset else [])+[(12,6),(120,0x1234),(16,0x56),(20,0x3ffdf1)] or
            cpu.reg_read(UC_ARM_REG_R0)!=0x3ffdf1):
        raise ValueError((writes,reads))
    print('reset',reset,'scratch fault',bad_read,'returned interrupt mask')


if __name__=='__main__':
    image,_=module('isp1582function.dll')
    for reset in (0,1):
        for fault in (False,True):
            run(image,reset,fault)
