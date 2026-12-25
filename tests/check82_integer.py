"""Check instructions reached by real ARM AAC vectors, not literal pools."""
from collections import Counter
from itertools import islice
from pathlib import Path
import sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from unicorn import UC_HOOK_BLOCK
from unicorn.arm_const import UC_ARM_REG_CPSR
from oasis50_compare import packets, wrap
from oasis50_dll import Library


def audit(path, units):
    lib=Library(path)
    seen={}
    hits=Counter()
    dis=Cs(CS_ARCH_ARM,CS_MODE_ARM)
    def block(c,pc,n,_):
        if c.reg_read(UC_ARM_REG_CPSR)&32 or n%4:
            raise ValueError('unexpected Thumb block')
        key=pc,n
        if key not in seen:
            ops=[i.mnemonic for i in dis.disasm(bytes(c.mem_read(pc,n)),pc)]
            if len(ops)*4!=n or any(op.startswith(('v','f','ldc','stc','mcr','mrc','cdp')) for op in ops):
                raise ValueError((hex(pc),ops))
            seen[key]=tuple(op for op in ops if op.startswith(('smmul','smmla','smmls')))
        hits.update(seen[key])
    lib.cpu.hook_add(UC_HOOK_BLOCK,block)
    for adts in (0,1):
        assert lib.start(b'\x11\x90')==0
        for unit in units:
            au=wrap(unit) if adts else unit
            lib.cpu.mem_write(lib.buf,au)
            assert lib.call('step',lib.buf,len(au),adts,lib.buf+4096)==4096
        assert lib.stop()==0
    lib.detach()
    print(path.parent.name,len(seen),dict(hits))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    units=list(map(bytes,islice(packets(),4)))
    assert len(units)==4
    for name in sys.argv[1:]:
        audit(Path(name),units)
