"""Single-page ARM lookup with fresh Unicorn table reads, for PC video only."""
from ctypes import CDLL, c_void_p, c_uint32, c_int, cast, POINTER, sizeof
from hashlib import sha256
from pathlib import Path
from threading import get_ident

import unicorn
from unicorn.arm_const import UC_ARM_REG_CP_REG as CP
from unicorn.unicorn_py3.unicorn import uclib
from gd13my_arm import Translation

PIN='5b526e4ce96ea0faf217ecb9236a3fae6e4ce4b53a338a6b14d2fc23c2080fef'
HOME=Path(__file__).resolve().parents[2]/'Workspace/astra92'
BINARY=HOME/f'page-{PIN}.dll'


class Pages:
    def __init__(self,cpu):
        if (not __debug__ or unicorn.__version__!='2.1.4' or sizeof(c_void_p)!=8 or
                not isinstance(cpu,unicorn.Uc) or cpu._arch!=unicorn.UC_ARCH_ARM or
                CP!=139 or sizeof(cpu._select_reg_class(CP))!=40 or
                any(k in vars(cpu) for k in ('mem_read','cpr_read','reg_read')) or
                BINARY.resolve(strict=True)!=BINARY or sha256(BINARY.read_bytes()).hexdigest()!=PIN):
            raise ValueError('verified raw ARM page reader required')
        self.engine=cpu
        self.owner=get_ident()
        self.active=False
        self.native=CDLL(str(BINARY)).oasis_page92
        self.native.argtypes=[POINTER(c_void_p),c_void_p,POINTER(c_uint32),c_uint32]
        self.native.restype=c_int
        self.api=(c_void_p*3)(cast(uclib.uc_reg_read,c_void_p),None,cast(uclib.uc_mem_read,c_void_p))
        self.out=(c_uint32*9)()

    def resolve(self,cpu,va):
        if self.active or self.engine is not cpu or self.owner!=get_ident():
            raise RuntimeError('wrong ARM lookup owner')
        if type(va) is not int or not 0<=va<1<<32:
            raise ValueError('32-bit ARM address required')
        self.active=True
        try:
            rc=self.native(self.api,cpu._uch,self.out,va)
            if rc:
                raise unicorn.UcError(rc,CP)
            kind,l1,l2,pa=self.out[3:7]
            if kind==1:
                return Translation(pa,l1)
            if kind==3:
                return Translation(pa,l1,l2)
            if kind==0:
                return None
            if kind==2:
                return Translation(None,l1,fault_status=5)
            if kind==4:
                return Translation(None,l1,l2,7)
            raise ValueError('invalid translation')
        finally:
            self.active=False
