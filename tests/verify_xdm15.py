"""Compile an isolated ARM state machine and exercise XDM ordering and ownership."""
from pathlib import Path
from tempfile import TemporaryDirectory
from struct import pack
import os
import subprocess
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_R0


def run(headers=None):
    if not __debug__:
        raise ValueError('assertions required')
    cc=Path(os.environ['GD13MY_HOME_CC'])
    with TemporaryDirectory() as tmp:
        elf=Path(tmp)/'x.elf'
        binary=elf.with_suffix('.bin')
        flags=[] if not headers else ['-I',headers/'xdcinc','-I',headers/'includes',
                    '-fno-short-enums','-Dxdc_target_types__=gnu/targets/arm/std.h']
        subprocess.run([cc,*flags,'-Os','-ffreestanding','-marm','-mcpu=cortex-a8','-mfloat-abi=soft',
                        '-Wall','-Werror','-nostdlib','-Wl,-Ttext=0x10000,-e,reserve15',
                        Path(__file__).with_name('abi_xdm15.c' if headers else 'xdm15.c'),'-o',elf,'-lc','-lgcc'],check=True)
        def tool(name):
            return cc.with_name('arm-none-eabi-'+name+'.exe')
        subprocess.run([tool('objcopy'),'-O','binary',elf,binary],check=True)
        symbols={l.split()[2]:int(l.split()[0],16) for l in
                 subprocess.check_output([tool('nm'),elf],text=True).splitlines()
                 if len(l.split())==3}
        cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        cpu.mem_map(0x10000,0x40000)
        cpu.mem_write(0x10000,binary.read_bytes())
    state,out,free,sp,end=0x30000,0x30100,0x30200,0x48000,0x49000
    def call(name,epoch,*args):
        for i,n in enumerate((state,epoch,*args)[:4]):
            cpu.reg_write(UC_ARM_REG_R0+i,n)
        cpu.reg_write(UC_ARM_REG_SP,sp)
        cpu.mem_write(sp,pack('<I',args[-1]))
        cpu.reg_write(UC_ARM_REG_LR,end)
        cpu.emu_start(symbols[name],end,count=6000)
        assert cpu.reg_read(UC_ARM_REG_PC)==end
        return cpu.reg_read(UC_ARM_REG_R0)
    def reset():
        cpu.mem_write(state,pack('<I',7)+bytes(76))
    def complete(ids,releases,busy=0,epoch=7):
        for addr,items in [(out,ids),(free,releases)]:
            cpu.mem_write(addr,pack('<20i',*(items+[0]*(20-len(items)))))
        return call('complete15',epoch,out,free,busy)
    reserve=lambda i:call('reserve15',7,i)
    done=lambda i:call('retire15',7,i)
    reset()
    assert reserve(0)==1 and reserve(1)==2
    assert complete([2],[2]) and not reserve(1)
    assert done(2) and reserve(1)==3 and not done(2)
    assert complete([1],[],1) and done(1) and not reserve(2)
    assert complete([],[],0) and not reserve(0)
    assert complete([],[1]) and reserve(0)==4
    assert not complete([4],[4],epoch=6)
    assert complete([4],[4]) and not call('retire15',6,4) and done(4)
    for ids,release,busy in [([1,1],[],0),([1],[1,1],0),([-1],[],0),([1],[2],0),([],[],2)]:
        reset()
        assert reserve(0)==1
        initial=bytes(cpu.mem_read(state+16,64))
        assert not complete(ids,release,busy) and not reserve(1)
        assert bytes(cpu.mem_read(state+16,64))==initial
    reset()
    for i in range(3600):
        n=reserve(i%8)
        assert n==i+1 and complete([n],[n]) and done(n)
    if headers:
        dims=(12,8,1952,8,88,172,1868,1948,84)
        assert cpu.mem_read(symbols['dimensions15'],36)==pack('<9I',*dims)
        addr=0x32000
        cases= [(0,1952,77,0),(1,1952,77,0),(0,1948,77,0),
                                      (0,1952,76,0),(0,1952,77,2)]
        reject=[(0,2),(4,801),(8,479),(12,1599),(16,0x91000000),(20,767999),
                (20,768001),(52,1),(68,1),(72,1),(76,1),(80,3)]
        for (status,size,used,busy),change in ([(case,None) for case in cases]+
                                                [(cases[0],bad) for bad in reject]):
            reset()
            assert reserve(0)==1
            cpu.mem_write(addr,bytes(1952))
            cpu.mem_write(addr,pack('<5I',size,used,1,0,99))
            cpu.mem_write(addr+1868,pack('<3I',1,0,99))
            cpu.mem_write(addr+1952,pack('<8I',0x90000000,*([0]*7)))
            cpu.mem_write(addr+172,pack('<6I',1,800,480,1600,0x90000000,768000))
            cpu.mem_write(addr+172+80,pack('<I',4))
            if change:
                cpu.mem_write(addr+172+change[0],pack('<I',change[1]))
            cpu.mem_write(addr+1948,pack('<I',busy))
            assert not call('accept15',6,status,77,addr)
            if call('accept15',7,status,77,addr):
                assert not change and (status,size,used,busy)==(0,1952,77,0)
                assert not reserve(0) and done(1) and reserve(0)==2
            else:
                assert (change or (status,size,used,busy)!=(0,1952,77,0)) and not reserve(1)
        print('IVIDDEC2 ARM32 sizes, offsets and five simulated replies and 12 packed descriptor faults passed')
    print('ARM lease sequence, 5 quarantine cases, 3600 rotations passed')


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--headers',type=Path)
    run(parser.parse_args().headers)
