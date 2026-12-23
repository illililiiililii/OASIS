"""Exercise stock HMI result handling and the branch after fix dispatch, offline."""
import json
import struct
import uuid
from hashlib import sha256
from pathlib import Path

import pefile
from unicorn import UC_HOOK_CODE, Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_PC, UC_ARM_REG_SP
from oasis53_arm import stock

PINS = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis64/stock.json'


def timer_match65():
    # Exercise only the stock timer register write and retry decision.
    from oasis_timer_block_evidence import ROM_SHA256, inspect_rom
    from oasis32_view import ROM
    from gd13my_mmio import GpTimer
    from unicorn import UC_HOOK_MEM_WRITE
    raw=ROM.read_bytes()
    assert sha256(raw).hexdigest()==ROM_SHA256
    _,read=inspect_rom(raw,include_reader=True)
    code=read(0x8400c310,0x38)[0]
    pointer=struct.unpack_from('<I',code,0x34)[0]
    cases=[]
    for delta in (-1,0,1):
        cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        cpu.mem_map(0x8400c000,4096)
        cpu.mem_write(0x8400c310,code)
        cpu.mem_map(pointer&~4095,4096)
        cpu.mem_map(0x20000,4096)
        cpu.mem_write(pointer,struct.pack('<I',0x20000))
        tick=0
        tm=GpTimer(lambda:tick)
        tm.write(0x24,4,0x43)
        tm.write(0x1c,4,1)
        # Replay x65h's last TMAR writes and the final observation before idle.
        tick=41315213
        tm.write(0x38,4,41315648)
        tick=41315297
        assert not tm.irq_pending()
        tick=41315301
        cpu.mem_write(0x20028,struct.pack('<I',tick))
        cpu.reg_write(UC_ARM_REG_R0,tick+delta)
        cpu.hook_add(UC_HOOK_MEM_WRITE,lambda c,k,a,s,v,u:tm.write(a-0x20000,s,v),
                     begin=0x20038,end=0x20038)
        cpu.emu_start(0x8400c310,0x8400c33c,count=11)
        pc=cpu.reg_read(UC_ARM_REG_PC)
        assert pc==(0x8400c688 if delta<0 else 0x8400c33c)
        assert tm.read(0x38,4)==tick+delta
        immediate=tm.irq_pending()
        assert immediate==(delta==0)
        tick+=1
        next_tick=tm.irq_pending()
        assert next_tick==(delta>=0)
        cases.append(dict(counter=tick-1,delta=delta,pc=hex(pc),immediate=immediate,next_tick=next_tick))
    return cases


def verify():
    files={k.lower():v for k,v in stock().items()}
    hashes=json.loads(PINS.read_text(encoding='utf8'))
    def image(name):
        assert sha256(files[name]).hexdigest()==hashes[name]['sha256']
        pe=pefile.PE(data=files[name])
        assert pe.OPTIONAL_HEADER.ImageBase==0x10000
        return pe
    pe=image('gddmedia.exe')
    def word(at):
        return struct.unpack('<I',pe.get_data(at-0x10000,4))[0]
    imports={f.address:f.name for d in pe.DIRECTORY_ENTRY_IMPORT
             if d.dll.lower()==b'hmi.dll' for f in d.imports}
    assert imports[word(0x11d9c)]==b'hmiCreateShot'
    assert imports[word(0x11d98)]==b'hmiGetShotHandle'
    key=uuid.UUID(bytes_le=pe.get_data(word(0x42c70)-0x10000,16))
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(0x10000,0x30000)
    cpu.mem_write(0x11d48,pe.get_data(0x1d48,0x40))
    cpu.reg_write(UC_ARM_REG_R5,0x30000)
    cpu.reg_write(UC_ARM_REG_SP,0x31000)
    decisions=[]
    for created in (0,1):
        for handle in (0,1):
            # No calls into HMI: resume after each import with a synthetic return.
            cpu.reg_write(UC_ARM_REG_R0,created)
            cpu.emu_start(0x11d48,0x11d54,count=5)
            assert cpu.reg_read(UC_ARM_REG_PC)==0x11d54
            cpu.reg_write(UC_ARM_REG_R0,handle)
            cpu.emu_start(0x11d5c,0x11d84,count=16)
            assert cpu.reg_read(UC_ARM_REG_PC)==0x11d84
            assert struct.unpack('<I',cpu.mem_read(0x30020,4))[0]==created
            assert struct.unpack('<I',cpu.mem_read(0x30008,4))[0]==handle
            result=cpu.reg_read(UC_ARM_REG_R4)
            assert result==created
            decisions.append([created,handle,result])
    pe=image('drfish.exe')
    cpu.mem_write(0x1db50,pe.get_data(0xdb50,32))
    cpu.hook_add(UC_HOOK_CODE,lambda c,*_: c.emu_stop(),begin=0x1dbf0,end=0x1dbf0)
    accepted=0
    for flags in range(256):
        for second in (0,1,2,255):
            cpu.mem_write(0x300a0,bytes((flags,second)))
            cpu.emu_start(0x1db50,0x1db70,count=8)
            pc=cpu.reg_read(UC_ARM_REG_PC)
            assert pc==(0x1db70 if flags&1 and flags&6 and second>1 else 0x1dbf0)
            accepted+=int(pc==0x1db70)
    return dict(timer=timer_match65(),shot=str(key),create_handle_result=decisions,post_dispatch_accepted=accepted,
                post_dispatch_cases=1024)


if __name__=='__main__':
    if not __debug__: raise ValueError('assertions required')
    print(json.dumps(verify(),indent=2))
