"""Read-only installer API/sector observation for a volatile .061 apply. Run with the local OEM bench adapter."""
import json
from pathlib import Path
import runpy
import sys
from struct import unpack
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR
from gd13my_arm import instruction
import verify_gd13my_oem_media as bench
import gd13my_install_space as space

SITES = {0x38544: ('delete',0x58030),0x38654:('create',0x58074),
         0x38724:('write',0x580a8),0x387a4:('mkdir',0x580c8),0x38d44:('truncate',0x58230)}


def observe(log):
    original = bench.trace_oem_installer
    usage = space.FatUsage
    seq = [0]
    class Usage(usage):
        def __init__(self,read,first,last):
            self.values = {}
            self.active = False
            super().__init__(read,first,last)
            self.active = last-first+1 == 524288

        def update(self,lba,data):
            super().update(lba,data)
            i = lba-self.start
            if 0 <= i < self.fat_sectors:
                vals = unpack('<128I',data)
                if self.active:
                    old = self.values[i]
                    allocated = [i*128+j for j in range(128) if not old[j] and vals[j]]
                    freed = [i*128+j for j in range(128) if old[j] and not vals[j]]
                    if allocated or freed:
                        print(json.dumps(dict(api=seq[0],sector=i,allocated=len(allocated),freed=len(freed),
                                              first=allocated[:1],last=allocated[-1:])),file=log)
                self.values[i]=vals

    def attach(run,*args,**kw):
        result=original(run,*args,**kw)
        def api(cpu,pc,size,info):
            kind,slot=info
            try:
                if instruction(cpu,pc)!=0xe59fc004 or instruction(cpu,pc+12)!=slot:
                    return
                seq[0]+=1
                row=dict(api=seq[0],kind=kind,lr=hex(cpu.reg_read(UC_ARM_REG_LR)),ticks=run.clock_ticks())
                if kind in ('create','mkdir','delete'):
                    addr=cpu.reg_read(UC_ARM_REG_R0)
                    raw=bytearray()
                    for off in range(0,520,4):
                        word=instruction(cpu,addr+off)
                        raw.extend(word.to_bytes(4,'little'))
                        if word >> 16 == 0 or word & 65535 == 0:
                            break
                    path=raw.decode('utf-16le',errors='replace').split('\0')[0].replace('\\','/')
                    row['path']=path if path.lower().startswith('/diska/') else '<outside>'
                if kind=='write':
                    row['bytes']=cpu.reg_read(UC_ARM_REG_R0+2)
                print(json.dumps(row),file=log)
            except (ValueError, AttributeError, TypeError):
                print(json.dumps(dict(api=seq[0],kind='missing')),file=log)
        for pc,info in SITES.items():
            run.cpu.hook_add(UC_HOOK_CODE,api,info,begin=pc,end=pc)
        return result
    bench.trace_oem_installer=attach
    space.FatUsage=Usage


if __name__=='__main__':
    adapter=Path(sys.argv.pop(1))
    if '--volatile-writes' not in sys.argv or '--trace-installer' not in sys.argv:
        raise ValueError('Only the disposable virtual installer is supported')
    with Path(sys.argv[sys.argv.index('--frame')+1]).with_suffix('.allocation.jsonl').open('x') as log:
        observe(log)
        runpy.run_path(str(adapter),run_name='__main__')
