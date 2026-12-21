"""Read the OASIS 39 guest trace. Exercise .061 cleanup prefixes only in isolated ARM RAM."""
from hashlib import sha256
import json
import os
from pathlib import Path
from struct import pack,unpack_from

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP, UC_ARM_REG_PC, UC_ARM_REG_LR
import pefile

from oasis_dmb24 import VID,DMB,checked
from inspect_ce_pe import rom_exports

WORK=Path(__file__).resolve().parents[2]/'Workspace'
OUT=WORK/'astra44'
ARM=Cs(CS_ARCH_ARM,CS_MODE_ARM)


def module(path,pin):
    pe=pefile.PE(data=checked(path,pin))
    image=pe.get_memory_mapped_image()
    base=pe.OPTIONAL_HEADER.ImageBase
    names={v:k for k,v in rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS'])).items()}
    imports={i.address:names.get(i.ordinal) for d in pe.DIRECTORY_ENTRY_IMPORT
             if d.dll.lower()==b'coredll.dll' for i in d.imports}
    def thunk(pc):
        offset=pc-base
        assert [i.mnemonic for i in ARM.disasm(image[offset:offset+12],pc)]==['ldr','ldr','bx']
        return imports[unpack_from('<I',image,offset+12)[0]]
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(base,pe.OPTIONAL_HEADER.SizeOfImage)
    cpu.mem_write(base,image)
    cpu.mem_map(0x20000000,65536)
    cpu.reg_write(UC_ARM_REG_SP,0x2000fff0)
    return cpu,thunk


def scenario(cpu,thunk,entry,exit_pc,apis,wait_result=0):
    trace=[]
    def boundary(uc,pc,size,_):
        if pc not in apis:return
        name=thunk(pc)
        assert name==apis[pc]
        a,b=uc.reg_read(UC_ARM_REG_R0),uc.reg_read(UC_ARM_REG_R1)
        if name!='NKDbgPrintfW':
            trace.append([name,hex(a),hex(b) if name!='CloseHandle' else None])
        # OS primitive models. No driver dispatch, event signalling or DSP reply.
        uc.reg_write(UC_ARM_REG_R0,wait_result if name=='WaitForSingleObject' else 1)
        uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))
    cpu.hook_add(UC_HOOK_CODE,boundary)
    cpu.emu_start(entry,exit_pc,count=800)
    assert cpu.reg_read(UC_ARM_REG_PC)==exit_pc
    return trace


def vid(present,alternate=False,wait_result=0):
    cpu,thunk=module(WORK/'astra43/stock/videodev.dll',VID)
    ctx,task=0x20000100,0x20000400
    cpu.mem_write(ctx+12,pack('<I',task if present else 0))
    cpu.mem_write(task+28,pack('<IIII',0x11,0x22,1,0x33))
    cpu.reg_write(UC_ARM_REG_R0,0x20001000)
    cpu.reg_write(UC_ARM_REG_R1,ctx)
    # End before slot lookup, DSP dispatch and page reclamation.
    entry=0x1000b898 if alternate else 0x1000b2a4
    rows=scenario(cpu,thunk,entry,entry+40,
                  {0x1000e084:'NKDbgPrintfW',0x1000e074:'CloseHandle',
                   0x1000e134:'EventModify',0x1000e154:'WaitForSingleObject'},wait_result)
    assert [r[1] for r in rows if r[0]=='CloseHandle']==(['0x33','0x22','0x33','0x11'] if present else [])
    return rows


def general(wait_result=0):
    cpu,thunk=module(OUT/'stock/GDDTDMB.exe',DMB)
    for pc,target in [(0x524b0,0x51d84),(0x524b4,0x522b4),(0x524b8,0x508d4),
                      (0x524c0,0x55668),(0x524c8,0x55a64),(0x524d0,0x55c20),(0x524d4,0x554ac)]:
        ins,=ARM.disasm(bytes(cpu.mem_read(pc,4)),pc)
        assert ins.mnemonic=='bl' and ins.op_str==f'#{target:#x}'
    for addr,value in [(0x5249c,1),(0x5248c,1),(0x5247c,1),(0x52498,0x44),
                       (0x52494,0x51),(0x52484,0x52),(0x52478,0x53)]:
        loc=unpack_from('<I',cpu.mem_read(addr,4))[0]
        cpu.mem_write(loc,pack('<I',value))
    calls={}
    for ins in ARM.disasm(bytes(cpu.mem_read(0x522b4,0x1a0)),0x522b4):
        if ins.mnemonic in ('bl','blne'):
            site=int(ins.op_str[1:],16)
            name=thunk(site)
            assert name in ('EventModify','WaitForSingleObject','Sleep','CloseHandle','NKDbgPrintfW')
            calls[site]=name
    cpu.reg_write(UC_ARM_REG_LR,0x2000f000)
    rows=scenario(cpu,thunk,0x522b4,0x2000f000,calls,wait_result)
    assert [r[1] for r in rows if r[0]=='WaitForSingleObject']==['0x51','0x52','0x53']
    return rows


def guest():
    data=checked(WORK/'astra39/stock8.log','93274634645a7a4a63d570ad7d8766d969bb3ffca876f5d60f89ad276a327c5a')
    rows=[line.split() for line in data.decode('utf-8').splitlines()]
    out=[]
    for index,row in enumerate(rows):
        if row[2:5]!=['arm','0x3f6a0','stop']:continue
        seen=[]
        for item in rows[index:]:
            if item[2:3]==['post']:seen.append(['post',item[3]])
            if item[2:3]==['arm'] and item[4] in ('stop','free-request','deinit','close'):
                seen.append([int(item[1]),item[4],item[5]])
                if item[4]=='close':break
        assert [s[1] for s in seen]==['stop','free-request','deinit','close']
        out.append(seen)
    assert len(out)==12
    # Don't attribute a stop to the nearest UI action as a causal inference.
    timeline=[]
    for r in rows:
        if r[2:3]==['action']:
            timeline.append([int(r[1]),'input',' '.join(r[3:])])
        if r[2:3]==['arm'] and r[4] in ('stop','deinit','vid-open'):
            timeline.append([int(r[1]),r[4],r[5]])
    return dict(viewer=out,events=timeline)


def cleanup_evidence():
    cpu,thunk=module(OUT/'stock/GDDTDMB.exe',DMB)
    def target(pc,expected):
        i,=ARM.disasm(bytes(cpu.mem_read(pc,4)),pc)
        assert i.mnemonic=='bl' and i.op_str==f'#{expected:#x}'
    target(0x49600,0x9b7f0)
    target(0x496a8,0x9b7f0)
    assert thunk(0x9b7f0)=='ReadMsgQueue'
    assert thunk(0x45fb0)=='ExtEscape'
    for site in (0x5ad58,0x5d240):
        for offset,call in [(0,0x56e40),(16,0x5576c),(40,0x5950c),(52,0x55a64)]:
            target(site+offset,call)
    assert unpack_from('<I',cpu.mem_read(0x55f3c,4))[0]==0x220868
    for alternate in (False,True):
        assert vid(True,alternate)==vid(True,alternate,0xffffffff)
        assert not vid(False,alternate)
    return dict(flush_import='ReadMsgQueue',modeled_wait_failed_same_close_order=['0x220810','0x220868'])


if __name__=='__main__':
    if not __debug__:raise ValueError()
    print(json.dumps(dict(checks=cleanup_evidence(),no_worker=vid(False),modeled_worker=vid(True),
                          modeled_app_threads=general(),saved_trace=guest()),indent=2))
