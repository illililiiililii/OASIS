"""Read-only .061 DrFish/AV evidence. No hardware or privileged menus."""
from hashlib import sha256
import json
import struct

import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R4, UC_ARM_REG_PC, UC_ARM_REG_SP

from oasis53_arm import stock


def literal(pe, va, text):
    base=pe.OPTIONAL_HEADER.ImageBase
    image=pe.get_memory_mapped_image()
    word=struct.unpack_from('<I',image,va-base)[0]
    assert word&0x0f7f0000==0x051f0000
    pool=va+8+(1 if word&0x800000 else -1)*(word&4095)
    ptr=struct.unpack_from('<I',image,pool-base)[0]
    assert text.encode('utf-16le') in image[ptr-base:ptr-base+144]
    return dict(load=hex(va),literal=hex(ptr),label=text)


def gate(pe):
    # Start AFTER the fix retrieval. Exercise only the original branch through
    # 17174, not the GPS library, serial port or callee. No I/O hooks.
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(0x17000,4096)
    cpu.mem_map(0x2000000,4096)
    cpu.mem_write(0x17150,pe.get_data(0x17150-pe.OPTIONAL_HEADER.ImageBase,0x30))
    cpu.reg_write(UC_ARM_REG_SP,0x2000000)
    targets={0x17174:'dispatch',0x17180:'error',0x17194:'skip'}
    counts=dict.fromkeys(targets.values(),0)
    for success in (0,1):
        for flags in range(256):
            cpu.reg_write(UC_ARM_REG_R4,success)
            cpu.mem_write(0x2000005,bytes([flags]))
            cpu.emu_start(0x17150,0x17174,count=9 if success else 2)
            pc=cpu.reg_read(UC_ARM_REG_PC)
            expected='error' if not success else ('dispatch' if flags&1 and flags&6 else 'skip')
            assert targets[pc]==expected
            counts[expected]+=1
    return counts


def report():
    files={k.lower():v for k,v in stock().items()}
    result={}
    for name,items in {
        'drfish.exe':[(0x11b20,'COM2:'),(0x16d2c,'COM2:'),(0x17188,'navGetFixEx'),(0x111bc,'Trimble GPS')],
        'gddmedia.exe':[(0x41ed4,'Engineering Mode')],
        'ucomh_new.exe':[(0x17764,'explorer.exe')],
    }.items():
        data=files[name]
        pe=pefile.PE(data=data,fast_load=True)
        result[name]=dict(sha256=sha256(data).hexdigest(),
                          references=[literal(pe,*pair) for pair in items])
        if name=='drfish.exe':
            result[name]['post_fix_arm']=gate(pe)
    return result


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('run with checks enabled')
    print(json.dumps(report(),indent=2))
