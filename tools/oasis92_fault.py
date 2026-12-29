"""PC-only registers for the CE abort handler. No cached guest state."""
from contextlib import contextmanager
from ctypes import byref, sizeof
from threading import get_ident

from unicorn import Uc, UcError, UC_ARCH_ARM
from unicorn.arm_const import UC_ARM_REG_CP_REG as CP
from unicorn.unicorn_py3.unicorn import uclib

from oasis89_snap import Snapshots


@contextmanager
def fault_writes(cpu):
    """Keep one CP15 slot per FSR/FAR selector. Each write reaches Unicorn in order."""
    if (not isinstance(cpu, Uc) or cpu._arch != UC_ARCH_ARM or
            any(name in vars(cpu) for name in ('cpr_write', '_reg_write', '_do_reg_write', '_select_reg_class'))):
        raise ValueError('raw ARM coprocessor required')
    cls = cpu._select_reg_class(CP)
    names = ('cp', 'is64', 'sec', 'crn', 'crm', 'opc1', 'opc2', 'val')
    if (tuple(n for n,t in cls._fields_) != names or sizeof(cls) != 40 or
            tuple(getattr(cls,n).offset for n in names) != (0,4,8,12,16,20,24,32)):
        raise ValueError('unsupported CP15 layout')
    slots = {}
    for crn, opc2 in ((5,0), (5,1), (6,0), (6,2)):
        cell = cls(15,0,0,crn,0,0,opc2)
        slots[(15,0,crn,0,opc2,0,False)] = cell, byref(cell)
    native = uclib.uc_reg_write
    original = cpu.cpr_write
    tid = get_ident()
    active = closed = False

    def store(*args, **kwargs):
        nonlocal active
        if active or closed or tid != get_ident():
            raise RuntimeError('invalid fault writer use')
        if (kwargs or len(args) != 8 or type(args[-1]) is not int or not 0 <= args[-1] <= 0xffffffff
                or args[6] is not False or not all(type(x) is int for x in args[:6])):
            return original(*args, **kwargs)
        slot = slots.get(args[:-1])
        if slot is None:
            return original(*args)
        cell, ptr = slot
        active = True
        try:
            cell.val = args[-1]
            status = native(cpu._uch, CP, ptr)
            if status:
                raise UcError(status, CP)
        finally:
            active = False

    cpu.cpr_write = store
    try:
        yield
    finally:
        closed = True
        if cpu.cpr_write is not store:
            raise RuntimeError('replaced fault writer')
        del cpu.cpr_write


@contextmanager
def fault_registers(guest, *, observer=Snapshots):
    """Install exception read groups and CP15 writes only for this guest."""
    hooks = guest.guest_exceptions
    if hooks.snapshots is not None:
        raise ValueError('observer already present')
    with fault_writes(guest.cpu):
        hooks.snapshots = observer(guest.cpu)
        try:
            yield hooks.snapshots
        finally:
            hooks.snapshots = None
