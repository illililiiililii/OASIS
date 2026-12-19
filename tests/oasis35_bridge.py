"""Isolate .061 DSP bridge event selection and message stores. No device."""
from pathlib import Path
from struct import pack, unpack_from
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1,
    UC_ARM_REG_R5, UC_ARM_REG_R8, UC_ARM_REG_SP)
from oasis_vid24_static import checked
import pefile


def run():
    path = Path('D:/gd13my-h264-neon/build/ti-codec-static/rom/dsp_bridge.dll')
    raw = checked(path, '4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae')
    pe = pefile.PE(data=raw)
    base = pe.OPTIONAL_HEADER.ImageBase
    data = pe.get_memory_mapped_image()
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(base, (len(data)+4095)&~4095)
    cpu.mem_write(base, data)
    cpu.mem_map(0x10000, 0x10000)
    table, = unpack_from('<I',data,0x256120)
    assert table == base+0x25a190

    def stop(start, end):
        cpu.emu_start(base+start, base+end, count=100)
        assert cpu.reg_read(UC_ARM_REG_PC) == base+end

    def store(slot, payload):
        cpu.reg_write(UC_ARM_REG_SP, 0x1f000)
        cpu.reg_write(UC_ARM_REG_R0, slot)
        cpu.reg_write(UC_ARM_REG_R1, 0x13000)
        cpu.mem_write(0x13000,payload)
        # Stop at InterlockedExchange. Do not signal or assume consumption.
        stop(0x256094,0x258c40)
        assert cpu.reg_read(UC_ARM_REG_R1)==1
        return cpu.reg_read(UC_ARM_REG_R0)

    def select(word, broadcast=False):
        cpu.reg_write(UC_ARM_REG_SP, 0x1f000)
        cpu.mem_write(0x1f004,pack('<I',word))
        cpu.reg_write(UC_ARM_REG_R5,0x11000)
        cpu.mem_write(0x11544,pack('<II',0x777,int(broadcast)))
        cpu.mem_write(0x1108c,pack('<I',0x12000))
        cpu.mem_write(0x12000,pack('<III',0x555,0xb01,0))
        cpu.reg_write(UC_ARM_REG_R8,0xfff)
        # Stop before WaitForSingleObject / EventModify or no-match exit.
        end=0x255390 if broadcast else 0x255388 if word&0xfff==0xb01 else 0x255398
        stop(0x255330,end)
        return None if end==0x255398 else cpu.reg_read(UC_ARM_REG_R0)

    first=pack('<III',0x11110b01,1,2)
    second=pack('<III',0x22220b01,3,4)
    # Synthetic mailbox *contents*, never used as DMA completions.
    for payload in (first,second):
        addr=store(7,payload)
        assert addr==table+112 and bytes(cpu.mem_read(addr+4,12))==payload
    assert store(8,first)==table+128
    assert select(0x11110b01)==select(0x22220b01)==0x555
    assert select(0x11110b00) is None
    assert select(0x11110b00,True)==0x777
    assert select(0x22220b01,True)==0x777
    print('Same index targets same three words. Low 12-bit event match, alternate event and miss verified.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    run()
