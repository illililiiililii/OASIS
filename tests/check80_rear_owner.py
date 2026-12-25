"""Offline ARM comparison of the .061 manager event with and without a previous paint."""
from hashlib import sha256
from pathlib import Path
from struct import pack,unpack
import pefile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_LR,UC_ARM_REG_SP,UC_ARM_REG_PC
from media17_lab import ARCHIVE_NAMES, AV_EXE, app_files, rom_exports
import os


def load():
    exports=rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS']))
    for name,ordinal in (('SetWindowPos',247),('KillTimer',876),('InvalidateRect',250),('GetWindowDC',270),
                         ('FillRect',935),('BitBlt',903),('TransparentImage',906)):
        if exports.get(name)!=ordinal:
            raise ValueError('unexpected COREDLL ordinal for '+name)
    root=Path(__file__).resolve().parents[1]/'build/native-faces-lcd/app/GD13MY'
    raw=dict(app_files(*[(root/i).read_bytes() for i in ARCHIVE_NAMES]))[AV_EXE]
    if sha256(raw).hexdigest()!='2a65681b0dd27524f08578b2c50fcd9382551736c49d8acdfbbc644a169cc2a7':
        raise ValueError('expected stock .061 AV')
    with pefile.PE(data=raw) as pe:
        imports={i.address:(d.dll.lower(),i.name or i.ordinal) for d in pe.DIRECTORY_ENTRY_IMPORT for i in d.imports}
        base=pe.OPTIONAL_HEADER.ImageBase
        image=pe.get_memory_mapped_image()
        def dest(a):
            return imports[unpack('<I',image[a-base:a-base+4])[0]]
        assert dest(0x53590)==(b'libsystem.dll',b'lSystemGetRearViewState')
        for site,ordinal in ((0x81654,247),(0x81594,876),(0x815c4,250),(0x81904,270),(0x81844,935),(0x818d4,903),(0x81a34,906)):
            assert dest(site+12)==(b'coredll.dll',ordinal)
        return base,image


def exercise(base,image,prior,kind):
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(base,(len(image)+4095)&~4095)
    cpu.mem_write(base,image)
    owner,render,layer,stub,end=0x200000,0x201000,0x202000,0x203000,0x203100
    cpu.mem_map(owner,0x6000)
    def set32(a,v):cpu.mem_write(a,pack('<I',v))
    def get(a):return unpack('<I',cpu.mem_read(a,4))[0]
    set32(get(0x53590),stub)
    set32(owner+8,0x123)
    set32(owner+0x2c,render)
    set32(owner+0x30,prior)
    set32(render+0x68,layer)
    set32(layer+4,2)
    calls=[]
    def hook(c,pc,size,ctx):
        def reg(i):return c.reg_read(UC_ARM_REG_R0+i)
        if pc==0x81594:
            assert (reg(0),reg(1))==(0x123,0x149)
            calls.append('kill')
        elif pc==0x26a4c:
            calls.append('helper')
        elif pc==0x81904:
            calls.append('dc')
        elif pc==0x78cb0:
            assert reg(0)==render
            calls.append('draw'+str(get(layer+4)))
        elif pc==0x81834:
            calls.append('release')
        elif pc==stub:
            calls.append('rear')
        elif pc==0x815c4:
            assert (reg(0),reg(1),reg(2))==(0x123,0,0)
            calls.append('invalidate'+str(get(layer+4)))
        else:
            return
        c.reg_write(UC_ARM_REG_R0,2 if pc==stub else 1)
        c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))
    cpu.hook_add(UC_HOOK_CODE,hook)
    def invoke(pc):
        cpu.reg_write(UC_ARM_REG_R0,owner)
        cpu.reg_write(UC_ARM_REG_R0+2,kind)
        cpu.reg_write(UC_ARM_REG_SP,owner+0x5ff0)
        cpu.reg_write(UC_ARM_REG_LR,end)
        cpu.emu_start(pc,end,count=1024)
        assert cpu.reg_read(UC_ARM_REG_PC)==end
    invoke(0x534e0)
    if kind==4:
        assert calls==['kill','helper']+(['dc','draw2','release'] if prior else [])+['rear','invalidate3']
        assert get(render+0x18)==1 and get(layer+4)==3
        invoke(0x530c0)
        assert calls[-1]=='draw3' and get(owner+0x30)==1
    else:
        assert calls==(['dc','draw2','release'] if prior else [])
        assert get(render+0x18)==kind-2 and get(layer+4)==2
    return calls


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    image=load()
    for k in (2,3,4):
        for prior in (0,1):
            print(k,prior,exercise(*image,prior,k))
