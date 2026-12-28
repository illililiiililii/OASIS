"""PC trial. Reuse initialized ctypes structures, not live CP15 values."""
from contextlib import contextmanager
from ctypes import sizeof,byref
from threading import get_ident

from unicorn import UC_ARCH_ARM,Uc,UcError
from unicorn.arm_const import UC_ARM_REG_CP_REG as CP
from unicorn.unicorn_py3.unicorn import uclib

# SCTLR, TTBCR, TTBR0, TTBR1, DACR, VBAR. No writes and no speculative reads.
SELECTORS=((1,0),(2,2),(2,0),(2,1),(3,0),(12,0))


@contextmanager
def address_registers(cpu):
    """Install a private reader for exactly one ARM engine during a CE test."""
    if (not isinstance(cpu,Uc) or cpu._arch!=UC_ARCH_ARM
            or any(name in vars(cpu) for name in ('cpr_read','reg_read','_do_reg_read'))):
        raise ValueError('raw ARM adapter required')
    cls=cpu._select_reg_class(CP)
    fields=('cp','is64','sec','crn','crm','opc1','opc2','val')
    if (tuple(n for n,t in cls._fields_)!=fields or sizeof(cls)!=40 or
            tuple(getattr(cls,k).offset for k in fields)!=(0,4,8,12,16,20,24,32)):
        raise ValueError('unknown CP15 ctypes layout')
    regs={}
    for crn,opc2 in SELECTORS:
        cell=cls(15,0,0,crn,0,0,opc2)
        regs[(15,0,crn,0,opc2,0,False)]=(cell,byref(cell))
    read=uclib.uc_reg_read
    original=cpu.cpr_read
    tid=get_ident()
    active=False
    closed=False

    def sample(*args,**kw):
        nonlocal active
        if closed or get_ident()!=tid or active:raise RuntimeError('invalid CP15 reader use')
        buf=regs.get(args) if not kw else None
        if buf is None:return original(*args,**kw)
        cell,ptr=buf
        active=True
        try:
            status=read(cpu._uch,CP,ptr)
            if status:raise UcError(status,CP)
            return cell.val
        finally:
            active=False

    cpu.cpr_read=sample
    try:yield
    finally:
        closed=True
        if cpu.cpr_read is not sample:raise RuntimeError('replaced CP15 reader')
        del cpu.cpr_read
