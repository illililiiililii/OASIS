"""Win64 read-only CP15 and instruction snapshot for the PC CE model."""
from ctypes import CDLL, c_void_p, c_uint32, c_int, cast, POINTER, sizeof
from hashlib import sha256
from pathlib import Path
from threading import get_ident

import unicorn
from unicorn import UcError
from unicorn.arm_const import UC_ARM_REG_CP_REG as CP
from unicorn.unicorn_py3.unicorn import uclib

from gd13my_arm import Translation, translate, translated_instruction
from oasis89_snap import Snapshots

PIN = 'b0f1b30345d95085f84670b5c888b70e1cbc7b483b6feb5174aea1e8ddb6591a'
HOME = Path(__file__).resolve().parents[2]/'Workspace/astra92'
BINARY = HOME/f'walk-{PIN}.dll'


class Walk(Snapshots):
    def __init__(self, cpu, *, compare=False):
        super().__init__(cpu)
        if (not __debug__ or unicorn.__version__ != '2.1.4' or sizeof(c_void_p) != 8
                or CP != 139 or sizeof(cpu._select_reg_class(CP)) != 40
                or any(name in vars(cpu) for name in ('mem_read','reg_read','cpr_read'))
                or BINARY.resolve(strict=True).parent != HOME.resolve(strict=True)
                or sha256(BINARY.read_bytes()).hexdigest() != PIN):
            raise ValueError('unavailable PC observer')
        self.native = CDLL(str(BINARY)).oasis_observe92
        self.native.argtypes = [POINTER(c_void_p), c_void_p, POINTER(c_uint32)]
        self.native.restype = c_int
        self.api = (c_void_p*3)(*(cast(r, c_void_p) for r in (
            uclib.uc_reg_read, uclib.uc_reg_read_batch, uclib.uc_mem_read)))
        self.out = (c_uint32*9)()
        self.engine, self.owner = cpu, get_ident()
        self.active = False
        self.compare = compare
        self.checked = 0

    def instruction(self, cpu):
        if self.engine is not cpu or self.owner != get_ident() or self.active:
            raise RuntimeError('foreign or reentrant observer')
        self.active = True
        try:
            status = self.native(self.api, cpu._uch, self.out)
            if status:
                raise UcError(status, CP)
            psr, pc, lr, kind, l1, l2, pa, valid, op = self.out
            if kind == 0:
                source = None
            elif kind == 1:
                source = Translation(pa, l1)
            elif kind == 2:
                source = Translation(None, l1, fault_status=5)
            elif kind == 3:
                source = Translation(pa, l1, l2)
            elif kind == 4:
                source = Translation(None, l1, l2, 7)
            else:
                raise ValueError('unknown descriptor')
            result = psr, pc, lr, source, op if valid else None
            if self.compare:
                a,b,c = self.context(cpu)
                ref = translate(cpu,b)
                assert result == (a,b,c,ref,None if a&0x20 else translated_instruction(cpu,ref))
                self.checked += 1
            return result
        finally:
            self.active = False
