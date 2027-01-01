"""Isolated, non-installable test of the .061 stock warning layer before camera paint."""
from hashlib import sha256
from struct import pack,unpack
import sys
import json
import pefile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0 as R,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_PC
from check_a011_pair import RADIO10,R13,RADIO,folder,read,app_files
from check_a011_readback import record
from check_a011_radio import blobs

PIN='117078c20238ac46f39f09f8323608b6c0504e1ed16c887afa3804044886778f'


DISPATCH_PIN='07d99e3cbb95f9ed06ba3a83266b0b123ff71a91934d341b00b842c84675eae8'


def build(*,dispatch=False):
    if not __debug__:raise ValueError('offline only')
    spec=record('enhanced',R13)
    raw=read(folder('enhanced',R13)/'USB/GD13MY',tuple(spec['archive']))
    prior,=[v for k,v in app_files(*raw) if k.casefold()==RADIO]
    assert sha256(prior).hexdigest()==spec['files'][RADIO]==RADIO10
    new=blobs(pc_rear14='dispatch' if dispatch else True)[1]
    assert len(prior)==len(new)==635904 and sha256(new).hexdigest()==(DISPATCH_PIN if dispatch else PIN)
    with pefile.PE(data=new) as pe:
        assert pe.OPTIONAL_HEADER.ImageBase==0x10000
        imports={i.address:(d.dll.lower(),i.name or i.ordinal)
                 for d in pe.DIRECTORY_ENTRY_IMPORT for i in d.imports}
        assert imports[0x9f6b8]==(b'libsystem.dll',b'lSystemGetRearViewState')
        assert pe.sections[-2].Misc_VirtualSize<=pe.sections[-2].SizeOfRawData
    return new


def run_case(image,mode,state,misaligned=False):
    owner,renderer,node,stub=0x200000,0x201000,0x202000,0x203000
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(0x10000,(len(image)+4095)&~4095)
    cpu.mem_write(0x10000,image)
    cpu.mem_map(owner,0x6000)
    def store(a,n):cpu.mem_write(a,pack('<I',n))
    def get(a):return unpack('<I',cpu.mem_read(a,4))[0]
    store(0x9f6b8,stub)
    store(owner+8,0 if mode=='window' else 41)
    store(owner+0x2c,renderer)
    store(owner+0x30,int(mode=='painted'))
    store(renderer+0x68,node if mode!='missing' else 0)
    store(renderer+0x6c,2 if mode=='multiple' else 1)
    store(renderer+0x44,int(mode!='disabled'))
    store(renderer+0x34,int(mode!='unbuffered'))
    store(node+4,3 if mode=='active' else 2)
    store(node+0x20,0 if mode=='bitmap' else 0x204000)
    sp=owner+0x5ff0-int(misaligned)*4
    cpu.reg_write(UC_ARM_REG_SP,sp)
    cpu.reg_write(UC_ARM_REG_LR,0x1234)
    cpu.reg_write(R+4,owner)
    seen=[]
    def hook(c,pc,size,ctx):
        if pc==stub:
            assert c.reg_read(UC_ARM_REG_SP)%8==0
            seen.append('read')
            if mode=='replaced':store(renderer+0x68,0)
            if mode=='changed':store(owner+8,42)
            c.reg_write(R,state)
            c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))
        if pc==0x5314c:
            assert [c.reg_read(R+i) for i in range(3)]==[owner,2,0]
            seen.append('prepare')
        if pc in (0x815c4,0x78cb0,0x81654):raise ValueError('unexpected invalidation, paint or window change')
    cpu.hook_add(UC_HOOK_CODE,hook)
    cpu.emu_start(0x53780,0x53790,count=1024)
    assert cpu.reg_read(UC_ARM_REG_PC)==0x53790 and cpu.reg_read(UC_ARM_REG_SP)==sp
    assert cpu.reg_read(UC_ARM_REG_LR)==0x1234 and cpu.reg_read(R+4)==owner
    assert cpu.reg_read(R+2)==0 and cpu.reg_read(R)==renderer
    expect=mode=='ready' and state==2
    assert seen.count('prepare')==int(expect)
    assert get(node+4)==(3 if expect or mode=='active' else 2)
    assert get(owner+0x30)==int(mode=='painted')
    return int(expect)


def audit(*,dispatch=False):
    raw=build(dispatch=dispatch)
    if dispatch:
        from check81_av import exercise
        from contextlib import redirect_stdout
        with redirect_stdout(sys.stderr):exercise(raw,2232)
    with pefile.PE(data=raw) as pe:image=pe.get_memory_mapped_image()
    cases=[run_case(image,k,s,m) for k in ('ready','changed','replaced','window','painted','active',
                    'unbuffered','missing','disabled','multiple','bitmap')
           for s in (0,1,2,3,258,0xffffffff) for m in (False,True)]
    assert len(cases)==132 and sum(cases)==2
    return dict(version='A011-R14',physical=False,release=False,installed=False,
                app=sha256(raw).hexdigest(),prior=RADIO10,bytes=len(raw),arm_cases=len(cases),
                prepared=sum(cases),unchanged=len(cases)-sum(cases),status_2_assumed=True)


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--dispatch']):raise ValueError('no device arguments')
    print(json.dumps(audit(dispatch=bool(sys.argv[1:])),indent=2))
