"""Exercise the private CE ARM handle_touch, with a visible AA window model."""
from hashlib import sha256
from struct import unpack
import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_PC
from oasis35_package import ROOT


def exercise(name, pin, handler, active, visible, head):
    raw = (ROOT/name/'i30nav.dll').read_bytes()
    if not __debug__ or sha256(raw).hexdigest() != pin:
        raise ValueError('need the matching private nav module and enabled assertions')
    pe = pefile.PE(data=raw)
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    base, state, stop = pe.OPTIONAL_HEADER.ImageBase, 0x25000, 0x2fff8
    cpu.mem_map(base, 0x30000-base)
    cpu.mem_write(base,pe.get_memory_mapped_image())

    def view(uc,addr,size,ctx):
        uc.reg_write(UC_ARM_REG_R0,1)
        uc.reg_write(UC_ARM_REG_PC,uc.reg_read(UC_ARM_REG_LR))

    for pc in (active, visible):
        cpu.hook_add(UC_HOOK_CODE,view,begin=base+pc,end=base+pc)

    def send(msg, enabled=True):
        cpu.mem_write(state+0x68,bytes([enabled]))
        for i,v in enumerate((1,state,msg,75)):
            cpu.reg_write(UC_ARM_REG_R0+i,v)
        cpu.reg_write(UC_ARM_REG_SP,0x2fff0)
        cpu.reg_write(UC_ARM_REG_LR,stop)
        cpu.emu_start(base+handler,stop,count=500)
        assert cpu.reg_read(UC_ARM_REG_PC)==stop

    def actions():
        count,=unpack('<I',cpu.mem_read(state+head+4,4))
        assert count<=32
        return [x>>19 for x in unpack('<%dI'%count,cpu.mem_read(state+head+12,4*count))]

    send(0x201)
    assert actions()==[2]
    # MOVE while disabled causes the native reader reset. A held contact
    # returns on enable. No time filter, and no new physical press yet.
    send(0x200,False)
    assert not actions() and cpu.mem_read(state+0x6a,1)==bytes([1])
    send(0x201)
    send(0x202)
    held=actions()
    for _ in range(2):
        send(0x201)
        send(0x202)
    assert actions()==held+[2,3,2,3]
    print(name,'after reset',held,'including two real taps',actions())
    return held


if __name__=='__main__':
    before=exercise('pcm43-worker','c6792de5b1c128fd247ec5d4ed40db05e24566c0689c85a680082d2ccf0b6a92',
                    0x2d24,0x2068,0x21dc,0x6c)
    after=exercise('pcm46-worker','ccd0388ca0af2c7a61b0027830f5a5cca4364047514fe2d0e223529764cac216',
                   0x2d38,0x2094,0x2208,0x70)
    assert before==[2,3] and after==[]
