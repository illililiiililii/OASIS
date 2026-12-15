"""Compare full scalar ARM UYVY writes with independent byte layout and guards."""
from pathlib import Path
import os,subprocess,tempfile,struct
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_SP,UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_R0

def run(word,strip=False):
    cc=Path(os.environ['GD13MY_HOME_CC'])
    with tempfile.TemporaryDirectory() as temp:
        out=Path(temp)/'probe.bin'
        subprocess.run([cc,'-marm','-march=armv4t', *(['-DOASIS_WORD17'] if word else []), *(['-DOASIS_STRIP19'] if strip else []),'-mfloat-abi=soft','-Os','-ffreestanding',
                        '-nostdlib','-Wl,-Ttext=0x10000,-e,entry',
                        '-Itests','-Isrc/ce','-x','c','-','-lc','-lgcc','-o',out],input=b"""
#include <stdint.h>
#include "pack17.h"
int entry(const I30VideoGeometry *g, const unsigned char *src, unsigned char *dst,
          size_t capacity, size_t pitch) { return oasis_pack17(g,src,dst,capacity,pitch); }
""",check=True)
        entry=struct.unpack_from('<I',out.read_bytes(),24)[0]
        binary=out.with_suffix('.raw')
        subprocess.run([cc.with_name('arm-none-eabi-objcopy.exe'),'-O','binary',out,binary],check=True)
        code=binary.read_bytes()
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(0x10000,0x300000)
    cpu.mem_write(0x10000,code)
    raw=bytes((i*151+i//37)&255 for i in range(576000))
    for misalign,pitch,short in [(0,1600,0),(0,1632,0),(1,1600,0),(0,1603,0),(0,1600,1),(0,1599,0),(0,0xffffffff,1)]:
        cap=min(0xffffffff,479*pitch+1600)-short
        want=bytearray(b'\xaa'*800000)
        cpu.mem_write(0x180000,bytes(want))
        cpu.mem_write(0x40000+misalign,raw)
        cpu.mem_write(0x20000,struct.pack('<6I',800,480,0,0,800,480))
        cpu.mem_write(0x30000,struct.pack('<I',pitch))
        cpu.reg_write(UC_ARM_REG_SP,0x30000)
        cpu.reg_write(UC_ARM_REG_LR,0x1f000)
        for j,v in enumerate((0x20000,0x40000+misalign,0x180010+misalign,cap)):
            cpu.reg_write(UC_ARM_REG_R0+j,v)
        cpu.emu_start(entry,0x1f000,count=35000000)
        good=not short and pitch>=1600
        assert cpu.reg_read(UC_ARM_REG_PC)==0x1f000 and cpu.reg_read(UC_ARM_REG_R0)==good
        if good:
            for row in range(480):
                i=16+misalign+row*pitch
                k=384000+row//2*400
                want[i+1:i+1600:2]=raw[row*800:(row+1)*800]
                want[i:i+1600:4]=raw[k:k+400]
                want[i+2:i+1600:4]=raw[k+96000:k+96400]
        assert bytes(cpu.mem_read(0x180000,len(want)))==want
    print('7 ARM pack and guard cases passed')
if __name__=='__main__' and __debug__:
    run(False)
    run(True)
    run(False,True)
