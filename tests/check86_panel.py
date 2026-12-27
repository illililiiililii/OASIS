"""Validate the original panel handler on stock .061. Never execute shutdown or access hardware."""
from hashlib import sha256
import json
from struct import unpack_from
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP, UC_ARM_REG_PC
from oasis53_arm import stock
from oasis86_stock import PANEL
import view_gd13my as v
import pefile


def check():
    if not __debug__:
        raise RuntimeError("checks required")
    raw=next(data for name,data in stock().items() if name.lower()=='ucomh_new.exe')
    assert sha256(raw).hexdigest()=='be9fbee622233b65a6f6c5775cee98fa93017ccf115ab53beb181a2ca6b3c029'
    pe=pefile.PE(data=raw,fast_load=True)
    base=pe.OPTIONAL_HEADER.ImageBase
    image=pe.get_memory_mapped_image()
    def word(addr):
        return unpack_from('<I',image,addr-base)[0]
    assert word(0x19b00)==0xeb000000 | ((0x1b378-0x19b08)//4)
    assert word(0x19b10)==0xe3a0200c and word(0x19b24)==0xe593f004
    assert word(word(0x19cd8))==0x3bd50 and word(0x3bd54)==0x172ac
    assert word(0x172b4)==0xe1a06002 and word(0x175f0)==0xe356000c
    assert word(0x1b374)==0x3dc30 and word(0x1b464)==0x3dc58
    assert image[0x3dc58-base:].startswith(b' Exit to explor shell')
    assert image[0x3dc30-base:].startswith(b' Exit to Calibration shell')
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(0x1b000,0x1000)
    cpu.mem_write(0x1b288,image[0x1b288-base:0x1b468-base])
    cpu.mem_map(0x14000,0x1000)
    cpu.hook_add(UC_HOOK_CODE,lambda uc,*_:uc.emu_stop(),begin=0x14840,end=0x14840)
    cpu.mem_map(0x100000,0x3000)
    events={key:packet for key,(packet,_) in v.NAVIGATION_KEYS.items()}
    events['menu']=v.NAVIGATION_MENU_PACKET
    def run(keys,entry,log):
        cpu.mem_write(0x100000,bytes(4096))
        calls=[]
        for index,key in enumerate(keys,1):
            packet=events[key]
            assert packet[:2]==b'\x60\x02' and packet[3:]==b'\x01'
            cpu.reg_write(UC_ARM_REG_SP,0x102000)
            cpu.reg_write(UC_ARM_REG_LR,0x101000)
            cpu.reg_write(UC_ARM_REG_R0,0x100000)
            cpu.reg_write(UC_ARM_REG_R1,packet[2])
            cpu.emu_start(entry,0x101000,count=32,timeout=200000)
            if cpu.reg_read(UC_ARM_REG_PC)==0x14840:
                assert cpu.reg_read(UC_ARM_REG_R0)==log
                calls.append(index)
                cpu.emu_start(cpu.reg_read(UC_ARM_REG_LR),0x101000,count=5)
            assert cpu.reg_read(UC_ARM_REG_PC)==0x101000
            assert cpu.reg_read(UC_ARM_REG_R0)==int(index in calls)
        return calls
    result={}
    for label,keys,expected in [('viewer',PANEL,[11]),('published',('position',)+PANEL,[12]),
                               ('short',PANEL[:-1],[]),('interrupted',PANEL[:5]+('menu',)+PANEL[5:],[])]:
        result[label]=run(keys,0x1b378,0x3dc58)
        assert result[label]==expected
        assert not run(keys,0x1b288,0x3dc30)
    return result


if __name__=='__main__':
    print(json.dumps(check()))
