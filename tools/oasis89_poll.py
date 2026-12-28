"""Optional host-only CPSR reader. Keep all interrupt latches, vector entries and deadlines."""
from ctypes import byref, sizeof
from unicorn import UC_ARCH_ARM, Uc, UcError
from unicorn.arm_const import UC_ARM_REG_CPSR
from unicorn.unicorn_py3.unicorn import uclib
from gd13my_arm import exception_entry


def reader(guest):
    """Use the per-engine register cell from oasis_perf_boot, never a cached value."""
    cpu=guest.cpu
    if not isinstance(cpu,Uc) or cpu._arch!=UC_ARCH_ARM:
        raise ValueError('ARM CPU required')
    read=uclib.uc_reg_read
    raw=cpu._select_reg_class(UC_ARM_REG_CPSR)()
    if sizeof(raw) not in (4,8):
        raise ValueError('unsupported CPSR register width')
    cell=byref(raw)

    def poll(engine,address):
        if engine is not cpu:
            raise ValueError('cross-engine poll')
        intc=guest.irq_controller
        now=guest.clock_units
        if intc is None or now<guest.irq_poll_at:
            return
        guest.irq_poll_at=now+1024
        status=read(engine._uch,UC_ARM_REG_CPSR,cell)
        if status:
            raise UcError(status,UC_ARM_REG_CPSR)
        cpsr=raw.value
        if cpsr&0x80 or intc.active is not None:
            return
        pending=intc.pending()
        if pending:
            intc.active=pending[0]
            guest.irq_counts[intc.active]+=1
            exception_entry(engine,cpsr,address,vector_offset=0x18,mode=0x12,return_offset=4,mask_async=True)

    return poll
