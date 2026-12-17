"""Control a bounded, optional native block callback counter."""
from ctypes import c_int, c_uint64
from gd13my_arm import instruction
from observe_ce_dispatch import owner_token
from oasis_fat_extent_trace import ENTRY, EXIT, OPCODES
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R6

BASE = 0xc02c1000
LIMIT = 0xc02d5000


class FatBlockHistogram:
    def __init__(self, library):
        self.library = library
        library.oasis_fat_hist_reset.argtypes = ()
        library.oasis_fat_hist_enable.argtypes = (c_int,)
        for name in ('oasis_fat_hist_total', 'oasis_fat_hist_outside', 'oasis_fat_hist_slots'):
            getattr(library, name).restype = c_uint64
        library.oasis_fat_hist_at.argtypes = (c_uint64,)
        library.oasis_fat_hist_at.restype = c_uint64
        if library.oasis_fat_hist_slots() != (LIMIT - BASE) // 4:
            raise ValueError('unexpected histogram bounds')
        self.reset()

    def reset(self):
        self.library.oasis_fat_hist_reset()

    def enable(self, value=True):
        self.library.oasis_fat_hist_enable(int(value))

    def report(self):
        rows = []
        for index in range(self.library.oasis_fat_hist_slots()):
            count = self.library.oasis_fat_hist_at(index)
            if count:
                rows.append({'pc': hex(BASE + index * 4), 'blocks': count})
        rows.sort(key=lambda row: (-row['blocks'], row['pc']))
        total, outside = self.library.oasis_fat_hist_total(), self.library.oasis_fat_hist_outside()
        if sum(row['blocks'] for row in rows) + outside != total:
            raise ValueError('histogram count mismatch')
        return {'scope': 'block callbacks by VA only; no physical mapping or CPU-time claim',
                'total': total, 'outside_or_unaligned': outside, 'rows': rows}


class TargetScope:
    def __init__(self, cpu, histogram, read_trace, cluster=322478):
        self.cpu, self.histogram, self.read_trace, self.cluster = cpu, histogram, read_trace, cluster
        self.active = None
        self.completed = self.errors = 0
        self.halted = False

    def attach(self):
        for pc in (ENTRY, EXIT):
            self.cpu.hook_add(UC_HOOK_CODE, self._callback, begin=pc, end=pc)

    def _callback(self, cpu, pc, size, _):
        if self.halted:
            return
        try:
            if size != 4 or instruction(cpu, pc) != OPCODES[pc]:
                raise ValueError('unexpected stock extent opcode')
            owner = owner_token(cpu)
            if not owner:
                raise ValueError('missing owner')
            obj = cpu.reg_read(UC_ARM_REG_R6)
            if pc == ENTRY and cpu.reg_read(UC_ARM_REG_R0) == self.cluster:
                if self.read_trace.context_info(owner, obj)['target_scope']:
                    if self.active is not None or self.completed:
                        raise ValueError('repeated or nested target extent')
                    self.active = owner, obj
                    self.histogram.reset()
                    self.histogram.enable()
            elif pc == EXIT and self.active == (owner, obj):
                self.histogram.enable(False)
                self.active = None
                self.completed += 1
        except Exception:
            self.histogram.enable(False)
            self.active = None
            self.errors += 1
            self.halted = True

    def report(self):
        if self.active:
            self.histogram.enable(False)
        return {'completed': self.completed, 'errors': self.errors, 'pending': bool(self.active),
                'halted': self.halted, 'histogram': self.histogram.report()}
