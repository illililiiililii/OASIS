"""Opt-in ordered Unicorn vector entry for a single isolated PC ARM engine."""
from contextlib import contextmanager
from ctypes import CDLL, c_uint32, c_uint64, c_int, c_void_p, cast, POINTER, sizeof
from hashlib import sha256
from pathlib import Path
from threading import get_ident

import unicorn
from unicorn.arm_const import (UC_ARM_REG_CPSR, UC_ARM_REG_SPSR, UC_ARM_REG_LR, UC_ARM_REG_PC,
                               UC_ARM_REG_CP_REG)
from unicorn.unicorn_py3.unicorn import uclib

PIN = 'baa36ef7eaa93241dc98235ae4c9541d3d1102891ddeb7314d75cdf6aac83a2e'
HOME = Path(__file__).resolve().parents[2]/'Workspace/astra92'
BINARY = HOME/f'entry-{PIN}.dll'
WORDS = (UC_ARM_REG_CPSR,UC_ARM_REG_SPSR,UC_ARM_REG_LR,UC_ARM_REG_PC)
ROUTES = ((4,0x1b,4,False),(12,0x17,4,True),(16,0x17,8,True),(24,0x12,4,True))


@contextmanager
def vector_entry(cpu):
    if (not __debug__ or unicorn.__version__!='2.1.4' or not isinstance(cpu,unicorn.Uc)
            or cpu._arch!=unicorn.UC_ARCH_ARM or sizeof(c_void_p)!=8 or UC_ARM_REG_CP_REG!=139
            or WORDS!=(3,13,10,11)
            or any(cpu._select_reg_class(reg) is not c_uint64 for reg in WORDS)
            or sizeof(cpu._select_reg_class(UC_ARM_REG_CP_REG))!=40
            or any(k in vars(cpu) for k in ('_entry92','cpr_read','reg_read','reg_write','_do_reg_write'))
            or BINARY.resolve(strict=True).parent!=HOME.resolve(strict=True)
            or sha256(BINARY.read_bytes()).hexdigest()!=PIN):
        raise ValueError('raw PC ARM model with matching ABI required')
    native = CDLL(str(BINARY)).oasis_entry92
    native.argtypes = [POINTER(c_void_p),c_void_p,POINTER(c_uint32),c_uint32,c_uint32,c_uint32]
    native.restype = c_int
    api = (c_void_p*2)(cast(uclib.uc_reg_read,c_void_p),cast(uclib.uc_reg_write,c_void_p))
    pair = (c_uint32*2)()
    routes = dict(zip(ROUTES,range(4),strict=True))
    owner = get_ident()
    active = closed = False

    def dispatch(engine,cpsr,pc,vector,mode,offset,mask):
        nonlocal active
        if engine is not cpu or active or closed or get_ident()!=owner:
            raise RuntimeError('wrong ARM vector owner')
        index = routes.get((vector,mode,offset,mask))
        if (index is None or type(cpsr) is not int or type(pc) is not int or
                not 0<=pc<=0xffffffff or not 0<=cpsr<=0xffffffff):
            return None
        active = True
        try:
            error = native(api,cpu._uch,pair,cpsr,pc,index)
            if error:
                raise unicorn.UcError(error,pair[1])
            return pair[0]
        finally:
            active = False

    cpu._entry92 = dispatch
    try:
        yield dispatch
    finally:
        closed = True
        if cpu._entry92 is not dispatch:
            raise RuntimeError('ARM vector owner replaced')
        del cpu._entry92
