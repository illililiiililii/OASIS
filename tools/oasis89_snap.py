"""Optional ARM exception read groups for PC timing experiments only."""
from ctypes import addressof, c_int, c_void_p, sizeof
from threading import get_ident
from weakref import ref

from unicorn import UC_ARCH_ARM, Uc, UcError
from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP
from unicorn.unicorn_py3.unicorn import uclib
from gd13my_arm import RM


def _group(cpu, registers):
    """Reuse storage, never a value. Only fixed, read-only ARM32 scalar groups."""
    owner = ref(cpu)
    slot = cpu._select_reg_class(registers[0])
    if sizeof(slot) not in (4, 8) or any(cpu._select_reg_class(r) is not slot for r in registers):
        raise ValueError('unsupported register class')
    count = len(registers)
    ids = (c_int * count)(*registers)
    cells = (slot * count)()
    pointers = (c_void_p * count)(*(addressof(cells) + i * sizeof(slot) for i in range(count)))
    read = uclib.uc_reg_read_batch
    thread = None
    active = False

    def sample(engine):
        nonlocal thread, active
        if engine is not owner():
            raise ValueError('cross-engine exception')
        if thread is None:
            thread = get_ident()
        if thread != get_ident() or active:
            raise RuntimeError('concurrent exception read')
        active = True
        try:
            status = read(engine._uch, ids, pointers, count)
            if status:
                raise UcError(status)
            return tuple(cells[:])
        finally:
            active = False

    return sample


class Snapshots:
    def __init__(self, cpu):
        if not isinstance(cpu, Uc) or cpu._arch != UC_ARCH_ARM:
            raise ValueError('ARM32 required')
        self.context = _group(cpu, (UC_ARM_REG_CPSR, UC_ARM_REG_PC, UC_ARM_REG_LR))
        self.prefetch = _group(cpu, (UC_ARM_REG_SP, *RM[:4]))
