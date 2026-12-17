"""Sample CPU IRQ mask at scheduled block services, not specifically IRQ polls."""
from ctypes import c_int, c_uint64, c_void_p, cast

from unicorn.arm_const import UC_ARM_REG_CPSR
from unicorn.unicorn_py3.unicorn import uclib


class IrqMaskSampler:
    def __init__(self, library, stride=256):
        self.library, self.stride = library, stride
        config = library.oasis_irq_sample_configure
        config.argtypes = (c_void_p, c_int, c_uint64)
        config.restype = c_int
        library.oasis_irq_sample_enable.argtypes = (c_int,)
        for name in ('eligible', 'masked', 'unmasked', 'errors'):
            getattr(library, 'oasis_irq_sample_' + name).restype = c_uint64
        if not config(cast(uclib.uc_reg_read, c_void_p), UC_ARM_REG_CPSR, stride):
            raise ValueError('IRQ sampler configuration failed')

    def enable(self, value=True):
        self.library.oasis_irq_sample_enable(int(value))

    def report(self):
        return {'stride': self.stride, **{
            name: getattr(self.library, 'oasis_irq_sample_' + name)()
            for name in ('eligible', 'masked', 'unmasked', 'errors')}}
