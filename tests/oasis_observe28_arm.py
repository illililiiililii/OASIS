"""ARM test of diagnostic inputs only. No hardware or driver calls."""
from struct import pack
from unicorn import UC_PROT_READ
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC
from oasis_pages26_arm import compile_probe


def run():
    cpu, pc = compile_probe("""
#include "ce_dsp_observe.h"
unsigned probe(const I30Lease *l, const I30StockObservation *o) {
    return i30_stock_blockers(l,o);
}
""")
    # Make each sample read-only during execution, including the lease.
    def check(extra, gen=1, state=3, missing=False, **changes):
        fields = dict(handle=42, slot=1, src=0x83600000, dst=0x8364b000,
                      size=2517, ok=1, status=0, codec=0, hide=1, hr=0)
        lease = [42,1,gen,fields['src'],fields['dst'],2517,0,state,0]
        fields.update(changes)
        cpu.mem_write(0x20000,pack('<9I',*lease))
        cpu.mem_write(0x20100,pack('<10I',*fields.values()))
        cpu.mem_protect(0x20000,4096,UC_PROT_READ)
        for reg, val in ((UC_ARM_REG_R0,0x20000),(UC_ARM_REG_R1,0 if missing else 0x20100),
                         (UC_ARM_REG_SP,0x2fff0),(UC_ARM_REG_LR,0x2fff8)):
            cpu.reg_write(reg,val)
        cpu.emu_start(pc,0x2fff8,count=2048)
        if cpu.reg_read(UC_ARM_REG_PC)!=0x2fff8 or cpu.reg_read(UC_ARM_REG_R0)!=(15|extra):
            raise AssertionError((lease,fields,extra,cpu.reg_read(UC_ARM_REG_R0)))

    for gen in (1,2,0xffffffff):
        for state in (3,4,5):
            check(0,gen,state)
    check(16,missing=True)
    check(32,slot=2)
    check(32,handle=43)
    check(64,dst=0)
    check(64,size=0)
    check(128,ok=0)
    check(128,status=1)
    check(128,codec=2)
    check(256,codec=0x65)
    check(512,hide=0)
    check(1024,hr=0x80004005)
    check(2048,state=8)
    print('ARM .061 observer: 21 cases; owner, DMA, scanout and unmap remain unproven')


if __name__ == '__main__':
    run()
