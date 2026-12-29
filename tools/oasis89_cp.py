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


@contextmanager
def scalar_registers(cpu, *, short_reads=False):
    """Reuse ARM32 scalar slots on a single observer thread. Never delay an IRQ poll."""
    from ctypes import c_uint64
    from unicorn.arm_const import UC_ARM_REG_CPSR,UC_ARM_REG_SPSR,UC_ARM_REG_PC
    from gd13my_arm import RM
    if (not isinstance(cpu,Uc) or cpu._arch!=UC_ARCH_ARM or
            any(n in vars(cpu) for n in ('reg_read','_reg_read','_do_reg_read','_select_reg_class'))):
        raise ValueError('raw ARM engine required')
    ids=(*RM,UC_ARM_REG_PC,UC_ARM_REG_CPSR,UC_ARM_REG_SPSR)
    if any(cpu._select_reg_class(r) is not c_uint64 for r in ids):
        raise ValueError('unknown ARM scalar class')
    cells={r:c_uint64() for r in ids}
    refs={r:(c,byref(c)) for r,c in cells.items()}
    tid=get_ident()
    active=False
    closed=False
    original=cpu.reg_read
    read=uclib.uc_reg_read
    if short_reads:
        # Isolated Win64 benchmark. Keep the GIL for the synchronous
        # scalar copy only. Neither emulation nor device I/O uses this call.
        from ctypes import PYFUNCTYPE, c_int, c_void_p
        from sys import platform
        signature=(c_void_p,c_int,c_void_p)
        if (platform!='win32' or sizeof(c_void_p)!=8 or read.argtypes!=signature
                or read.restype is not c_int):
            raise ValueError('reviewed Win64 uc_reg_read signature required')
        read=PYFUNCTYPE(c_int,*signature)(('uc_reg_read',uclib))

    def sample(reg_id,aux=None):
        nonlocal active
        if closed or get_ident()!=tid or active:raise RuntimeError('invalid scalar reader use')
        slot=refs.get(reg_id) if aux is None and type(reg_id) is int else None
        if slot is None:return original(reg_id,aux)
        cell,ptr=slot
        active=True
        try:
            cell.value=0
            status=read(cpu._uch,reg_id,ptr)
            if status:raise UcError(status,reg_id)
            return cell.value
        finally:active=False

    cpu.reg_read=sample
    try:yield
    finally:
        closed=True
        if cpu.reg_read is not sample:raise RuntimeError('replaced scalar reader')
        del cpu.reg_read


@contextmanager
def scalar_writes(cpu):
    """PC-only ARM32 integer writes. Keep every call and its side effects."""
    from ctypes import c_uint64
    from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_SPSR, UC_ARM_REG_PC
    from gd13my_arm import RM

    names=('reg_write','_reg_write','_do_reg_write','_select_reg_class')
    if not isinstance(cpu,Uc) or cpu._arch!=UC_ARCH_ARM or any(n in vars(cpu) for n in names):
        raise ValueError('raw ARM writer required')
    ids=frozenset((*RM,UC_ARM_REG_PC,UC_ARM_REG_CPSR,UC_ARM_REG_SPSR))
    if any(cpu._select_reg_class(r) is not c_uint64 for r in ids):
        raise ValueError('unsupported ARM integer class')
    # uc_reg_write consumes its argument synchronously. In particular, don't
    # batch PC or CPSR writes across a pending exception or a mode change.
    cell=c_uint64()
    ptr=byref(cell)
    tid=get_ident()
    active=False
    closed=False
    original=cpu.reg_write
    write=uclib.uc_reg_write

    def store(reg_id,value):
        nonlocal active
        if closed or get_ident()!=tid or active:
            raise RuntimeError('invalid scalar writer use')
        if type(reg_id) is not int or type(value) is not int or reg_id not in ids:
            return original(reg_id,value)
        active=True
        try:
            cell.value=value
            status=write(cpu._uch,reg_id,ptr)
            if status:raise UcError(status,reg_id)
        finally:
            active=False

    cpu.reg_write=store
    try:yield
    finally:
        closed=True
        if cpu.reg_write is not store:raise RuntimeError('replaced scalar writer')
        del cpu.reg_write
