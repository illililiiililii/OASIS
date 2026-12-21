"""Pinned stock and A009 views. No updater call, archive construction or persistent edits."""
from hashlib import sha256
import json
import os
from pathlib import Path

import capstone
import pefile
from unicorn.arm_const import UC_ARM_REG_R4,UC_ARM_REG_R5
from gates46_manager import cases
from gates47_results import BASE
from media7_arm import Arm
from oasis40_package import FOLLOW_DEST,load,app_files,OEM
from inspect_ce_pe import rom_exports


def digest(b):
    return sha256(b).hexdigest()


def exercise(data):
    vm=Arm(data)
    exports=rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS']))
    for va,api in [(0x38528,'GetFileAttributesW'),(0x38348,'CreateFileW'),
                   (0x38338,'ReadFile'),(0x38538,'CopyFileW'),(0x38288,'CreateWindowExW')]:
        assert vm.imports[vm.get(va+12)-vm.base]==['COREDLL.dll',exports[api]]
    def wide(at):
        return bytes(vm.cpu.mem_read(at,100)).decode('utf-16le').split('\0')[0]
    vm.cpu.reg_write(UC_ARM_REG_R4,0x500000)
    vm.run(0x1520,stop=0x11574)
    button=[vm.get(0x7f0000+i*4) for i in range(4)]
    result={}
    for attrs,stop in [(0xffffffff,0x15700),(32,0x156e4)]:
        vm.cpu.reg_write(UC_ARM_REG_R5,0x600000)
        vm.run(0x56b0,returns={0x28528:attrs},stop=stop)
        assert wide(vm.events[0][1][0])=='/DiskA/install.a'
        result['missing' if attrs==0xffffffff else 'present']=hex(vm.get(0x6000c4))
    assert result['present']!=result['missing']
    for value in (1,2,0xff):
        def read(h,ptr,n,got):
            assert h==33 and n==1
            vm.cpu.mem_write(ptr,bytes([value]))
            vm.put(got,1)
            return 1
        vm.cpu.reg_write(UC_ARM_REG_R4,0x500000)
        vm.run(0x4c84,returns={0x28348:33,0x285a8:0,0x28338:read,0x28318:1},stop=0x14d08)
        assert wide(vm.events[0][1][0])=='/DiskA/install.a'
        observed=vm.cpu.mem_read(0x500005,1)[0]
        assert observed==(2 if value==2 else 1)
        result[str(value)]=observed
    return button,result


def leaves(pe):
    return {(t.id,n.id,l.id):pe.get_data(l.data.struct.OffsetToData,l.data.struct.Size)
            for t in pe.DIRECTORY_ENTRY_RESOURCE.entries for n in t.directory.entries
            for l in n.directory.entries}


def main():
    assert __debug__
    name='/application/ucomh_new.exe'
    inv=json.loads(BASE.read_bytes())
    def get(home,ref):
        entries={p.lower():data for p,data in app_files(*load(home/'GD13MY'))}
        assert digest(entries[name])==inv[ref][name]['sha256']
        return entries
    factory=get(OEM,'stock_app')
    candidate=get(FOLLOW_DEST/'USB','a009_app')
    a,b=factory[name],candidate[name]
    pa,pb=pefile.PE(data=a),pefile.PE(data=b)
    assert pa.OPTIONAL_HEADER.AddressOfEntryPoint==pb.OPTIONAL_HEADER.AddressOfEntryPoint
    btn1,marker=exercise(a)
    btn2,other=exercise(b)
    resume=cases(a)['cases']
    assert resume==cases(b)['cases']
    assert marker==other and btn1==[336,405,129,53] and btn2==[336,368,129,53]
    assert pa.get_data(0x4c84,0x1730)==pb.get_data(0x4c84,0x1730)
    aa,bb=leaves(pa),leaves(pb)
    assert aa.keys()==bb.keys()
    icons={str(k):dict(size=len(s),stock=digest(s),a009=digest(bb[k])) for k,s in aa.items() if s!=bb[k]}
    assert len(icons)==2 and all(str((2,n,1042)) in icons for n in (101,102))
    cs=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_ARM)
    def ins(pe,va):
        i,=cs.disasm(pe.get_data(va-65536,4),va)
        return i.mnemonic+' '+i.op_str
    patches={}
    for va in (0x11528,0x1ffdc):
        patches[hex(va)]=dict(file=hex(pa.get_offset_from_rva(va-65536)),old=ins(pa,va),new=ins(pb,va))
    sections={}
    for s in pb.sections:
        off=s.PointerToRawData
        first=a[off:off+s.SizeOfRawData]
        second=b[off:off+s.SizeOfRawData]
        changed=[i+off for i,(m,n) in enumerate(zip(first,second)) if m!=n]
        key=s.Name.rstrip(b'\0').decode()
        if key=='.text':
            assert len(changed)==5 and {pa.get_rva_from_offset(o)&~3 for o in changed}=={0x1528,0xffdc}
        sections[key]=dict(start=hex(off),bytes=len(second),changed=len(changed),added=len(second)-len(first))
    header=pa.sections[0].PointerToRawData
    changes={hex(i):[x,y] for i,(x,y) in enumerate(zip(a[:header],b[:header])) if x!=y}
    # Pure file set model. It does not predict special .up rename handling.
    kept={k:digest(v) for k,v in candidate.items() if k!=name}
    assert len(kept)==121 and len(candidate)==122
    original={k:digest(v) for k,v in factory.items()}
    complete=original|kept|{name:digest(b)}
    retained=original|kept
    diff=[k for k in complete if retained[k]!=complete[k]]
    assert diff==[name]
    return dict(stock=digest(a),a009=digest(b),headers=changes,sections=sections,
                instructions=patches,resources=icons,button=[btn1,btn2],marker=marker,resume=resume,
                omission_model=dict(members=len(kept),different=diff))


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    print(json.dumps(main(),indent=2))
