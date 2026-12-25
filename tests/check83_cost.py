"""Compare retired IN copy paths in ARM state. Not a CE timing measurement."""
from pathlib import Path
from tempfile import TemporaryDirectory
from struct import unpack_from
import subprocess
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_BLOCK
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0
from test_ce_audio_preemption import CC


def measure(*extra):
    with TemporaryDirectory() as tmp:
        elf=Path(tmp)/'cost.elf'
        raw=elf.with_suffix('.bin')
        subprocess.run([CC,'-mcpu=cortex-a8','-marm','-mfloat-abi=soft','-Os','-ffunction-sections',
                        '-fdata-sections','-fshort-wchar','-nostartfiles',
                        '-Wl,--gc-sections,-e,exercise,-Ttext=0x10000',
                        '-DOASIS_PCM_WINDOW','-DOASIS_PEER70','-DOASIS_PREFIX81',
                        *extra,Path(__file__).with_name('ce_cost83.c'),'-o',elf],check=True)
        subprocess.run([CC.with_name('arm-none-eabi-objcopy.exe'),'-O','binary',elf,raw],check=True)
        entry,=unpack_from('<I',elf.read_bytes(),24)
        blob=raw.read_bytes()
    def block(cpu,addr,size,ctx):
        nonlocal total
        total+=size
    results={}
    for n in (1,4,5,64,256,508,511,512):
        cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        cpu.mem_map(0x10000,0x100000)
        cpu.mem_write(0x10000,blob)
        cpu.reg_write(UC_ARM_REG_SP,0xff000)
        cpu.reg_write(UC_ARM_REG_LR,0xfe000)
        cpu.reg_write(UC_ARM_REG_R0,n)
        total=0
        cpu.hook_add(UC_HOOK_BLOCK,block)
        cpu.emu_start(entry,0xfe000,count=2000000)
        if cpu.reg_read(UC_ARM_REG_PC)!=0xfe000 or cpu.reg_read(UC_ARM_REG_R0):
            raise ValueError((n,cpu.reg_read(UC_ARM_REG_R0)))
        results[n]=total//4
    return results


if __name__=='__main__':
    for flags in ((),('-DOASIS_BORROW83',)):
        print(flags,measure(*flags))
