"""Win64 offline only. Preserve the caller thread, object lifetime and stock ABI."""
from contextlib import contextmanager
from ctypes import c_void_p, c_uint64
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from threading import get_ident
import os
import sys

from unicorn import UC_ARCH_ARM,Uc,UcError
from unicorn.arm_const import UC_ARM_REG_PC,UC_ARM_REG_CPSR,UC_ARM_REG_SPSR
from unicorn.unicorn_py3.unicorn import uclib
from gd13my_arm import RM

UNIT=Path(__file__).resolve().parents[2]/'Workspace/astra92/regs1/scalar92.pyd'
DLL='010d85dce84b8f6ffaec3d5420f1b5f7768f859eb831be574c7da23e656ee8f1'
EXT='1023fe767958ded3ceb71b409bc963511d0d45abae77a0839b10cf80da0dfc6c'


def load():
    primary=Path(os.environ['LOCALAPPDATA'])/'i30-phase2-venv/Lib/site-packages/unicorn/lib/unicorn.dll'
    if (not __debug__ or sys.platform!='win32' or sys.version_info[:2]!=(3,15)
            or not sys._is_gil_enabled() or Path(uclib._name).resolve()!=primary
            or sha256(primary.read_bytes()).hexdigest()!=DLL or UNIT.resolve()!=UNIT
            or sha256(UNIT.read_bytes()).hexdigest()!=EXT):
        raise ValueError('private lab requires the reviewed Python and native libraries')
    spec=spec_from_file_location('scalar92',UNIT)
    adapter=module_from_spec(spec)
    spec.loader.exec_module(adapter)
    return adapter


@contextmanager
def registers(cpu):
    ids=frozenset((*RM,UC_ARM_REG_PC,UC_ARM_REG_CPSR,UC_ARM_REG_SPSR))
    if (not isinstance(cpu,Uc) or cpu._arch!=UC_ARCH_ARM or type(cpu).__name__!='UcAArch32'
            or type(cpu._uch) is not c_void_p or not cpu._uch.value
            or any(key in vars(cpu) for key in ('reg_read','_reg_read','_do_reg_read','_select_reg_class'))
            or any(cpu._select_reg_class(r) is not c_uint64 for r in ids)):
        raise ValueError('raw Win64 Unicorn ARM engine required')
    original=cpu.reg_read
    native=load().read
    owner=get_ident()
    active=closed=False

    def read(reg_id,aux=None):
        nonlocal active
        if closed or active or get_ident()!=owner:
            raise RuntimeError('invalid scalar reader use')
        if type(reg_id) is not int or aux is not None or reg_id not in ids:
            return original(reg_id,aux)
        active=True
        try:
            result=native(cpu,reg_id)
            if result<0:
                raise UcError(-result,reg_id)
            return result
        finally:
            active=False

    cpu.reg_read=read
    try:
        yield
    finally:
        closed=True
        if cpu.reg_read is not read:
            raise RuntimeError('replaced scalar reader')
        del cpu.reg_read
