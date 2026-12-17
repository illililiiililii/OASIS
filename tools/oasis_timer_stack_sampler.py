"""Bounded, read-only stack evidence for one pinned synthetic fault path.

The saved caller is only a candidate: two stack words and the current PC/LR
must match the pinned prologue, and instruction code still needs verification.
"""
from collections import Counter
from ctypes import CFUNCTYPE, c_int, c_uint32, c_uint64, c_void_p, cast
import struct

from unicorn.arm_const import UC_ARM_REG_CPSR, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP
from unicorn.unicorn_py3.unicorn import uclib

from gd13my_arm import translate


class TimerStackSampler:
    def __init__(self, library, cpu, contains_ram, stride=524288, translator=translate):
        self.library, self.cpu = library, cpu
        self.contains_ram, self.translator = contains_ram, translator
        self.stride = stride
        self.counts = Counter()
        self.callers = Counter()
        callback_type = CFUNCTYPE(None, c_uint32, c_uint32, c_uint32, c_uint32)
        self.callback = callback_type(self._sample)
        configure = library.oasis_stack_configure
        configure.argtypes = (c_void_p, callback_type, c_int, c_int, c_int, c_int, c_uint64)
        configure.restype = c_int
        library.oasis_stack_enable.argtypes = (c_int,)
        for name in ('reads', 'attempts', 'errors'):
            getattr(library, 'oasis_stack_' + name).restype = c_uint64
        if not configure(cast(uclib.uc_reg_read, c_void_p), self.callback,
                         UC_ARM_REG_PC, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_CPSR, stride):
            raise ValueError('stack sampler configuration failed')

    def _sample(self, pc, lr, sp, cpsr):
        try:
            if pc != 0x8400c348 or lr != 0x84022ec8:
                self.counts['different_pc_or_lr'] += 1
                return
            if cpsr & 0x1f != 0x13:
                self.counts['different_mode'] += 1
                return
            if sp & 3 or sp > 0xffffffff - 32:
                self.counts['invalid_sp'] += 1
                return
            words = []
            for address in (sp + 24, sp + 28):
                target = self.translator(self.cpu, address)
                if target is None or target.physical is None or not self.contains_ram(target.physical, 4):
                    self.counts['stack_unmapped_or_not_ram'] += 1
                    return
                words.append(struct.unpack('<I', self.cpu.mem_read(target.physical, 4))[0])
            if words[0] != lr:
                self.counts['saved_lr_mismatch'] += 1
                return
            # Do not persist arbitrary guest stack data.
            caller = words[1]
            if not 0x84000000 <= caller < 0x85000000 or caller & 3:
                self.counts['caller_outside_rom'] += 1
                return
            self.counts['candidate'] += 1
            self.callers[hex(caller)] += 1
        except Exception:
            # No Python exception may escape a C callback into Unicorn.
            self.counts['read_error'] += 1

    def enable(self):
        self.library.oasis_stack_enable(1)

    def report(self):
        return {'stride': self.stride, 'selected_reads': self.library.oasis_stack_reads(),
                'attempts': self.library.oasis_stack_attempts(),
                'register_errors': self.library.oasis_stack_errors(),
                'categories': dict(self.counts), 'candidate_callers': dict(self.callers)}
