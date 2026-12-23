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


def fix64(pe):
    """Run the .061 get-fix wrapper, emulating only COREDLL's memcpy."""
    from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2
    pe.parse_data_directories(directories=[1])
    base = pe.OPTIONAL_HEADER.ImageBase
    def word(va):
        return struct.unpack('<I',pe.get_data(va-base,4))[0]
    assert any(d.dll.lower()==b'coredll.dll' and i.ordinal==1044 and i.address==word(0x188c4)
               for d in pe.DIRECTORY_ENTRY_IMPORT for i in d.imports)
    # BL into the wrapper, MOVS on the result, then conditional processing
    # before the flag gate at 0x17150. The wrapper alone is not a fix.
    assert word(0x17140)==0xeb000000|((0x1a010-0x17148)//4)
    assert word(0x17144)==0xe1b04000 and word(0x1714c)==(0x1b000000|(((0x11820-0x17154)//4)&0xffffff))
    src, state = word(0x1a05c), word(0x1a060)
    assert (src,state)==(0xb6920,0xa5428)
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(0x10000,0xb0000)
    cpu.mem_write(0x1a010,pe.get_data(0x1a010-base,0x54))
    cpu.mem_write(src,bytes(range(200))*2)
    dst=0x80000
    out=[]
    for dest,ready in ((0,1),(dst,0),(dst,1)):
        cpu.reg_write(UC_ARM_REG_SP,0x70000)
        cpu.reg_write(UC_ARM_REG_LR,0x30000)
        cpu.reg_write(UC_ARM_REG_R0,dest)
        cpu.mem_write(state,bytes([ready]))
        cpu.mem_write(dst-1,b'Z'*402)
        cpu.emu_start(0x1a010,0x188b8 if dest and ready else 0x30000,count=30)
        if dest and ready:
            args=[cpu.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2)]
            assert cpu.reg_read(UC_ARM_REG_PC)==0x188b8 and args==[dst,src,400]
            cpu.mem_write(dst,bytes(cpu.mem_read(src,400)))
            cpu.emu_start(cpu.reg_read(UC_ARM_REG_LR),0x30000,count=4)
        value=cpu.reg_read(UC_ARM_REG_R0)
        error=int.from_bytes(cpu.mem_read(state+4,2),'little')
        assert cpu.reg_read(UC_ARM_REG_PC)==0x30000 and value==int(bool(dest and ready))
        assert error==(3 if not dest else 4 if not ready else 0)
        assert cpu.mem_read(dst-1,402)==b'Z'+(bytes(range(200))*2 if value else b'Z'*400)+b'Z'
        out.append(dict(destination=bool(dest),ready=ready,result=value,error=error,bytes=400*value))
    return out


def branches64(pe, name):
    """Pin the direct caller and zero-skip edges, without entering either service."""
    base = pe.OPTIONAL_HEADER.ImageBase
    def word(va):
        return struct.unpack('<I',pe.get_data(va-base,4))[0]
    if name=='gddmedia.exe':
        assert word(0x96f20+0x18)==0x42ba8 and word(0x42bd0)==0xe1b05000
        edges=[(0x42bcc,0xeb,0x11cd4),(0x42bd4,0x0a,0x42c64),(0x42bf4,0xeb,0x41ec0)]
    else:
        assert word(0x175f0)==0xe356000c
        edges=[(0x175f4,0x1a,0x177d8),(0x177b0,0xeb,0x38588)]
    for pc,opcode,target in edges:
        assert word(pc)==(opcode<<24)|(((target-pc-8)//4)&0xffffff)
    return [[hex(pc),{0xeb:'bl',0x0a:'beq',0x1a:'bne'}[op],hex(va)] for pc,op,va in edges]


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
            result[name]['fix_wrapper_arm']=fix64(pe)
        else:
            result[name]['branches']=branches64(pe,name)
    return result


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('run with checks enabled')
    print(json.dumps(report(),indent=2))
