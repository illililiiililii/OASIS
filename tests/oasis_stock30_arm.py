"""Run unaltered stock30 PE against pinned full .061 bytes in Unicorn."""
import json
import os
from pathlib import Path
import struct
import pefile
from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_ARM, Uc
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP, UC_CPU_ARM_CORTEX_A8
from build_stock30 import API, members, lab, inspect, rom_exports

PIN='4ad8a35acf7b65c3dac24c441a178d851d5e99ec9ceedc44a5b48641cb6c2dac'
STUB, STACK, HEAP=0x70000000,0x10000000,0x20000000


def run(pe, imports, files, minimum, fault, expected):
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
    base=pe.OPTIONAL_HEADER.ImageBase
    cpu.mem_map(base,pe.OPTIONAL_HEADER.SizeOfImage)
    cpu.mem_write(base,pe.get_memory_mapped_image())
    cpu.mem_map(STUB,4096)
    cpu.mem_map(STACK,65536)
    cpu.mem_map(HEAP,131072)
    cpu.reg_write(UC_ARM_REG_SP,STACK+65536)
    seen=set()
    handles={}
    code=None
    allocated=amount=queries=0
    def wide(ptr):
        return bytes(cpu.mem_read(ptr,520)).decode('utf-16le','replace').split(chr(0))[0].lower()
    def dispatch(name,a,b,c,d):
        nonlocal code,allocated,amount,queries
        if name=='GetProcessHeap': return 1
        if name=='HeapAlloc':
            assert b==8 and c<=131072
            allocated=c
            return HEAP
        if name=='HeapFree':
            assert allocated and c==HEAP
            allocated=0
            return 1
        if name=='GetFileAttributesW':
            return 32 if fault=='pending' else 0xffffffff
        if name=='GetLastError': return 5 if fault=='denied' else 2
        if name=='GetDiskFreeSpaceExW':
            queries+=1
            app=wide(a)=='\\diska\\'
            assert app or wide(a)=='\\diska3\\'
            free=minimum if app else 8<<20
            if (app and fault=='space') or (not app and fault=='settings') or (queries>2 and fault=='loss'):
                free-=1
            for pos,n in ((b,free),(c,(256 if app else 64)<<20),(d,free)):
                cpu.mem_write(pos,struct.pack('<Q',n))
            return 1
        if name=='CreateFileW':
            key=wide(a)
            assert key not in seen and b==0x80000000 and c==1
            assert struct.unpack('<III',cpu.mem_read(cpu.reg_read(UC_ARM_REG_SP),12))==(3,0,0)
            if fault=='missing': return 0xffffffff
            seen.add(key)
            handles[len(seen)]=[files[key],0]
            return len(seen)
        if name=='CloseHandle':
            del handles[a]
            return int(fault!='close')
        if name=='GetFileSize':
            data,pos=handles[a]
            cpu.mem_write(b,struct.pack('<I',int(fault=='high')))
            return len(data)+int(fault=='tail' or (fault=='drift' and pos>0))
        if name=='ReadFile':
            data,pos=handles[a]
            buf=data[pos:pos+c]
            if fault=='mutate': buf=buf[:-1]+bytes([buf[-1]^1])
            if fault=='short': buf=buf[:-1]
            handles[a][1]+=len(buf)
            amount+=len(buf)
            cpu.mem_write(b,buf)
            cpu.mem_write(d,struct.pack('<I',len(buf)))
            return 1
        if name=='OutputDebugStringW':
            assert 'hold' in wide(a)
            return 0
        if name=='ExitThread':
            code=a
            cpu.emu_stop()
            return 0
        raise AssertionError(name)
    for i,symbol in enumerate(imports):
        addr=STUB+4*i
        cpu.mem_write(base+int(symbol['iat_rva'],16),struct.pack('<I',addr))
        cpu.mem_write(addr,struct.pack('<I',0xe12fff1e))
    def hook(u,addr,*args):
        v=dispatch(API[(addr-STUB)//4],*(u.reg_read(UC_ARM_REG_R0+i) for i in range(4)))
        u.reg_write(UC_ARM_REG_R0,v)
    cpu.hook_add(UC_HOOK_CODE,hook,begin=STUB,end=STUB+4095)
    cpu.emu_start(base+pe.OPTIONAL_HEADER.AddressOfEntryPoint,0)
    assert code==expected and not allocated and not handles,(fault,code)
    if code in (7,8,9,10):
        assert len(seen)==119 and amount==165045242
    print(json.dumps(dict(case=fault,exit=code,opened=len(seen),bytes=amount)),flush=True)


if __name__=='__main__':
    exe=lab.WORK/'astra30/arm1/stock30.exe'
    if not __debug__ or lab.file_hash(exe)!=PIN: raise ValueError('unrecognized PE')
    abi=inspect(exe,rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS'])))
    assert tuple(i['name'] for i in abi['imports'])==API
    rows,minimum=members()
    files={'\\diska'+name.replace('/','\\').lower():data for name,data in rows}
    pe=pefile.PE(data=exe.read_bytes())
    for fault,status in [('denied',2),('pending',2),('space',2),('settings',2),('missing',3),
                         ('tail',4),('high',4),('short',5),('mutate',6),('clean',10),
                         ('drift',7),('loss',8),('close',9)]:
        run(pe,abi['imports'],files,minimum,fault,status)
