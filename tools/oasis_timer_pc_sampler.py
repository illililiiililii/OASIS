"""Research-only sampler for GPTIMER1 reads in an isolated native clock DLL."""
from collections import Counter
from ctypes import POINTER, Structure, c_int, c_uint64, c_void_p, cast

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC
from unicorn.unicorn_py3.unicorn import uclib


class _Sample(Structure):
    _fields_ = [('pc', c_uint64), ('lr', c_uint64), ('cpsr', c_uint64),
                ('units', c_uint64), ('read_index', c_uint64)]


class TimerPcSampler:
    def __init__(self, library, stride=32768):
        self.library = library
        configure = library.oasis_timer_sampler_configure
        configure.argtypes = (c_void_p, c_int, c_int, c_int, c_uint64)
        configure.restype = c_int
        library.oasis_timer_sampler_enable.argtypes = (c_int,)
        for name in ('reads', 'errors', 'count'):
            getattr(library, 'oasis_timer_sampler_' + name).restype = c_uint64
        library.oasis_timer_sampler_data.restype = POINTER(_Sample)
        if not configure(cast(uclib.uc_reg_read, c_void_p), UC_ARM_REG_PC, UC_ARM_REG_LR,
                         UC_ARM_REG_CPSR, stride):
            raise ValueError('timer sampler configuration failed')
        self.stride = stride

    def enable(self):
        self.library.oasis_timer_sampler_enable(1)

    def report(self):
        library = self.library
        count = library.oasis_timer_sampler_count()
        rows = library.oasis_timer_sampler_data()
        samples = [{'pc': hex(rows[i].pc), 'lr': hex(rows[i].lr), 'cpsr': hex(rows[i].cpsr),
                    'units': rows[i].units, 'read_index': rows[i].read_index}
                   for i in range(count)]
        return {'stride': self.stride, 'selected_reads': library.oasis_timer_sampler_reads(),
                'read_errors': library.oasis_timer_sampler_errors(), 'sample_count': count,
                'capacity': 4096, 'pc_counts': dict(Counter(row['pc'] for row in samples)),
                'samples': samples}
