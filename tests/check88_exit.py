"""Observe the .061 manager after Explorer creation, stopping at the CE API boundary."""
import json
from hashlib import sha256
from struct import pack, unpack_from
import pefile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_PC,UC_ARM_REG_SP,UC_ARM_REG_LR,UC_ARM_REG_R0,
                               UC_ARM_REG_R1,UC_ARM_REG_R5,UC_ARM_REG_R7,UC_ARM_REG_R8)
from oasis53_arm import stock
from inspect_ce import inspect_rom
from phase1_rom import module_details,module_headers,expand
from patch_gd13my_startup import STOCK_SHA
from check87_live import ROM,PINS
from oasis88_package import DOC


def core88():
    b=ROM.read_bytes()
    assert sha256(b).hexdigest()==PINS[ROM]
    rom,read=inspect_rom(b,include_reader=True)
    core=next(row for row in rom['contents'] if row['kind']=='module' and row['name'].lower()=='coredll.dll')
    exports={e['ordinal']:e for e in module_details(core,read)['exports']}
    _,_,sects=module_headers(core,read)
    size,start,packed,data_va,_,flags,_=next(row for row in sects if row[1]<=0x19718<row[0]+row[1])
    def block(ptr,n):
        try:
            return read(ptr,n)[0]
        except ValueError:
            if n==1: raise
            return block(ptr,n//2)+block(ptr+n//2,n-n//2)
    code=block(data_va,packed if flags&0x2000 else min(packed,size))
    if flags&0x2000:
        code=expand(code,int.from_bytes(code[:3],'little'))
    assert int(exports[544]['rva'],16)==0x19718
    return exports,start,code


def check():
    if not __debug__:
        raise ValueError('assertions required')
    raw=next(v for k,v in stock().items() if k.lower()=='ucomh_new.exe')
    assert sha256(raw).hexdigest()==STOCK_SHA
    pe=pefile.PE(data=raw)
    base=pe.OPTIONAL_HEADER.ImageBase
    data=pe.get_memory_mapped_image()
    exports,start,code=core88()
    imports={i.address:i.ordinal for e in pe.DIRECTORY_ENTRY_IMPORT if e.dll.lower()==b'coredll.dll' for i in e.imports}
    def symbol(thunk):
        ldr,indirect,branch,ptr=unpack_from('<4I',data,thunk-base)
        assert (ldr,indirect,branch)==(0xe59fc004,0xe59cc000,0xe12fff1c)
        return exports[imports[ptr]]['name']
    calls={k:symbol(k) for k in (0x38588,0x38318,0x385d8)}
    assert list(calls.values())==['CreateProcessW','CloseHandle','TerminateProcess']
    def trial(created,prior):
        cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        cpu.mem_map(base,0x80000)
        cpu.mem_write(base,data)
        cpu.mem_map(0x100000,0x10000)
        sp=0x10e000
        cpu.reg_write(UC_ARM_REG_SP,sp)
        cpu.reg_write(UC_ARM_REG_R5,0x101000)
        cpu.reg_write(UC_ARM_REG_R7,0x105000)
        cpu.reg_write(UC_ARM_REG_R8,0)
        cpu.mem_write(0x101124,pack('<I',0x102000))
        cpu.mem_write(0x102500,pack('<I',prior))
        events=[]
        def hook(u,pc,size,ctx):
            if pc not in calls and pc!=0x14840:
                return
            a,b=u.reg_read(UC_ARM_REG_R0),u.reg_read(UC_ARM_REG_R1)
            if pc==0x38588:
                pi=int.from_bytes(u.mem_read(sp+20,4),'little')
                assert pi==sp+28 and bytes(u.mem_read(a,26))=='explorer.exe\0'.encode('utf-16le')
                if created:
                    u.mem_write(pi,pack('<4I',0x2111,0x2112,0x2113,0x2114))
                events.append(['CreateProcessW',created])
            elif pc==0x14840:
                events.append(['success_log'])
            elif pc==0x38318:
                events.append(['CloseHandle',a])
            else:
                events.append(['TerminateProcess',a,b])
                u.emu_stop()
                return
            u.reg_write(UC_ARM_REG_R0,created if pc==0x38588 else 1)
            u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))
        cpu.hook_add(UC_HOOK_CODE,hook)
        cpu.emu_start(0x17764,0x177dc,count=100)
        expected=[['CreateProcessW',created]]
        if created: expected.append(['success_log'])
        if prior: expected.append(['CloseHandle',prior])
        expected.append(['TerminateProcess',66,100])
        assert events==expected
        # Execute the original wrapper and small-handle resolution. Do not dispatch the trap.
        ce=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        ce.mem_map(0,0x200000)
        ce.mem_write(start,code)
        ce.reg_write(UC_ARM_REG_SP,0x1f0000)
        for reg in (UC_ARM_REG_R0,UC_ARM_REG_R1):
            ce.reg_write(reg,cpu.reg_read(reg))
        ce.emu_start(0x19718,0x1974c,count=64)
        assert (ce.reg_read(UC_ARM_REG_PC),ce.reg_read(UC_ARM_REG_R0),ce.reg_read(UC_ARM_REG_R1))==(0x1974c,66,100)
        return events
    return dict(manager=STOCK_SHA,kernel=PINS[ROM],traces=[trial(a,b) for a in (0,1) for b in (0,0x1111)],
                scope='Isolated ARM. Synthetic CreateProcessW result and prior handle, no system trap or power event.')


if __name__=='__main__':
    result=check()
    out=DOC/'oasis88/exit.json'
    raw=(json.dumps(result,indent=2)+'\n').encode()
    if out.exists():
        assert out.read_bytes()==raw
    else:
        with out.open('xb') as f: f.write(raw)
    print(result['traces'])
