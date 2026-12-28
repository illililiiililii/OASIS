"""Run only the stock USB-resume decision with simulated file API results."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from gates45_check import baseline
from inspect_ce_pe import rom_exports
from media7_arm import Arm
from oasis40_package import app_files,load
from oasis26_oem import OEM
from unicorn.arm_const import UC_ARM_REG_R4,UC_ARM_REG_R5,UC_ARM_REG_R6,UC_ARM_REG_R11,UC_ARM_REG_R2


def cases(exe=None, *, pc_consent89=False):
    name='/application/ucomh_new.exe'
    if exe is None:
        exe,=[v for k,v in app_files(*load(OEM/'GD13MY')) if k.casefold()==name]
    digest=sha256(exe).hexdigest()
    ref=baseline()
    if pc_consent89:
        # This is the isolated ARM branch exercise, not a deployable identity.
        assert digest=='e4f3558ed96f5d7de595d5d4bafb975d9de64863e761d169a06374df743e11c1'
    else:
        assert digest in {ref[key][name]['sha256'] for key in ('stock_app','a009_app')}
    vm=Arm(exe)
    def wide(p):
        return bytes(vm.cpu.mem_read(p,100)).decode('utf16','ignore').split('\0')[0]
    exports=rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS']))
    for addr,api in [(0x38528,'GetFileAttributesW'),(0x38538,'CopyFileW')]:
        assert vm.imports[vm.get(addr+12)-vm.base]==['COREDLL.dll',exports[api]]
    results=[]
    for attrs,copy in [(0xffffffff,None),(0x20,None),(16,0),(16,1)]:
        for reg,val in [(UC_ARM_REG_R4,0x500000),(UC_ARM_REG_R5,0x600000),
                        (UC_ARM_REG_R6,0),(UC_ARM_REG_R11,0x700000)]:
            vm.cpu.reg_write(reg,val)
        vm.cpu.mem_write(0x600005,b'\1')
        stop=0x16330 if copy is not None else 0x16370
        vm.run(0x6298,returns={0x28528:attrs,0x28538:copy,0x4840:0},stop=stop)
        assert wide(vm.events[0][1][0])=='/DiskB'
        arg=vm.cpu.reg_read(UC_ARM_REG_R2)
        item=dict(attrs=hex(attrs),copy=copy,pc=hex(stop))
        if copy is not None:
            _,(src,dest,overwrite,_)=vm.events[1]
            assert wide(src)==r'\DiskB\install.exe' and wide(dest)==wide(arg)==r'\temp\install.exe'
            assert overwrite==0
            item.update(source=wide(src),launch_request=wide(arg))
        else:
            assert arg==0x11 and not any(pc==0x28538 for pc,_ in vm.events)
            item.update(fault=hex(arg))
        results.append(item)
    return dict(manager=digest,model='USB branch, simulated file calls only',cases=results)


if __name__=='__main__':
    if not __debug__:raise ValueError()
    print(json.dumps(cases(),indent=2))
