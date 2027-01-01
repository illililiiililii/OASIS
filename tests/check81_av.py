"""Exercise the actual .061 experimental ARM entry, never touch a CE device."""
from hashlib import sha256
from struct import pack
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0 as R, UC_ARM_REG_SP, UC_ARM_REG_PC
import pefile
from media17_lab import build, AV_EXE


def exercise(binary,variant=27):
    expected={27:'0f99eb0f50aa05fed5391a683e50ae8e74e74e11304b2e194186cb83b2be2cd3',
              38:'3401f40158a9af2e9b9091646a721104e477cd5bf20f806a859fdb95e81a8097'}
    if variant==2232:
        from check_a011_r14_warning import DISPATCH_PIN
        expected[variant]=DISPATCH_PIN
    if sha256(binary).hexdigest()!=expected[variant]:
        raise ValueError('wrong AV')
    pe=pefile.PE(data=binary)
    data=pe.get_memory_mapped_image()
    u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    u.mem_map(0x10000,(len(data)+4095)&~4095)
    u.mem_write(0x10000,data)
    sp,owner,renderer,node=0x301000,0x302000,0x303000,0x304000
    u.mem_map(0x300000,0x5000)
    words={sp+52:0x530d0,sp+20:owner,owner+44:renderer,owner+48:0,
           renderer+0x44:1,renderer+0x64:0,renderer+0x68:node,renderer+0x6c:1,
           node+4:3,node+8:0,node+0x3c:0,node+0x20:0x304300,node+0x38:0x304400,0x304400:0,node+0x30:0,node+0x28:0xc600ff}
    for p in (renderer+0x1c,node+0x10):
        for i,x in enumerate((0,0,800,480)):
            words[p+4*i]=x
    def stop(c,pc,size,user):
        if pc in (0x78d40,0x7f01c,0x7efcc,0x78db8):
            c.emu_stop()
    u.hook_add(UC_HOOK_CODE,stop)
    def run(changes=None,regs=None):
        for addr,v in (words|dict(changes or {})).items():
            u.mem_write(addr,pack('<I',v))
        for i,v in ({0:1,4:renderer,5:23,9:1}|dict(regs or {})).items():
            u.reg_write(R+i,v)
        u.reg_write(UC_ARM_REG_SP,sp)
        u.emu_start(0x78d3c,0,count=200)
        return u.reg_read(UC_ARM_REG_PC)
    assert run()==0x7f01c and u.reg_read(UC_ARM_REG_SP)==sp-48
    u.emu_start(0x7f060,0,count=25)
    assert u.reg_read(UC_ARM_REG_PC)==0x78db8 and u.reg_read(UC_ARM_REG_SP)==sp
    assert (u.reg_read(R+6),u.reg_read(R+7))==(0,0)
    for k,v in words.items():
        if k==sp+20:
            continue
        bad=0 if k in (renderer+0x68,node+0x20,node+0x38) else (0xffffffff if k==node+8 else v^1)
        assert run({k:bad})==0x78d40,hex(k)
    for reg in (0,5,9):
        assert run(regs={reg:0})==0x78d40
    if variant==2232:
        state={sp+52:0x79c38,sp+20:0x45,sp+56:owner,sp+68:0x53588,
               sp+28:37,owner+8:37,owner+48:1}
        assert run(state)==0x7f01c
        u.emu_start(0x7f060,0,count=25)
        assert u.reg_read(UC_ARM_REG_PC)==0x78db8 and u.reg_read(UC_ARM_REG_SP)==sp
        for k,v in ((sp+68,0x5353c),(sp+56,0),(sp+28,36),(owner+8,0),
                    (owner+44,0),(owner+48,0),(node+4,2),(renderer+0x6c,2),(node+0x30,1)):
            assert run(state|{k:v})==0x78d40
        assert run(state|{owner+8:0,sp+28:0})==0x78d40
        for reg in (0,5,9):
            assert run(state,{reg:0})==0x78d40
    # A normal layer call from the renderer still follows its original flags.
    for flags,dest in ((1,0x7f01c),(3,0x7efcc)):
        u.mem_write(node+4,pack('<I',flags))
        u.reg_write(R+4,renderer)
        u.reg_write(R,node)
        u.reg_write(R+1,23)
        u.emu_start(0x78db4,0,count=100)
        assert u.reg_read(UC_ARM_REG_PC)==dest
    print('stock branches 2, first copy and cleanup, rejected',len(words)+2)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('assertions required')
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--variant',choices=(27,38),type=int,default=27)
    variant=parser.parse_args().variant
    exercise(build(bluetooth=True,home54=True,home55=True,native55=True,home56=True,
                   home58=True,home59=True,home60=True,home61=True,home62=True,home63=True,
                   map64=True,map65=variant)[AV_EXE],variant)
