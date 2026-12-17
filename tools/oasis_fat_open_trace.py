"""Observe only opens of the known stock map file; never record other paths."""
from time import monotonic

from gd13my_arm import instruction, translate
from observe_ce_dispatch import owner_token
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R2

ENTRY, EXIT = 0xc02c2308, 0xc02c23ac
OPCODES = {ENTRY: 0xe92d40f0, EXIT: 0xe12fff1e}
TARGET = ('map', 'hm_le_3d.hafp')


def read_path(cpu, address, limit=512):
    """Bounded UTF-16 read through the active guest page tables, no writes."""
    if not address or address & 1:
        return None
    output = bytearray()
    while len(output) < limit * 2:
        virtual = address + len(output)
        if virtual > 0xffffffff:
            return None
        mapping = translate(cpu, virtual)
        if not mapping or mapping.physical is None:
            return None
        count = min(256, limit * 2 - len(output), 4096 - (virtual & 4095))
        data = bytes(cpu.mem_read(mapping.physical, count))
        for index in range(0, len(data), 2):
            if data[index:index + 2] == b'\0\0':
                return (output + data[:index]).decode('utf-16-le', errors='strict')
        output.extend(data)
    return None


def is_target(path):
    if path is None:
        return False
    parts = tuple(part.casefold() for part in path.replace('/', '\\').split('\\') if part)
    return parts[-2:] == TARGET


class OpenTrace:
    def __init__(self, cpu, ticks, owner_ids, *, capacity=4096, now=monotonic):
        self.cpu, self.ticks, self.owner_ids, self.now = cpu, ticks, owner_ids, now
        self.capacity = capacity
        self.open, self.records = {}, []
        self.starts = self.ends = self.unmatched = self.errors = self.unreadable = self.dropped = 0
        self.open_count = 0
        self.halted = False
        self.on_target_open = None

    def attach(self):
        for pc in (ENTRY, EXIT):
            self.cpu.hook_add(UC_HOOK_CODE, self._callback, begin=pc, end=pc)

    def target_active(self, owner):
        stack = self.open.get(owner, ())
        return bool(stack and stack[-1][0])

    def _callback(self, cpu, pc, size, _):
        if self.halted:
            return
        try:
            if size != 4 or instruction(cpu, pc) != OPCODES[pc]:
                self._halt_error()
                return
            owner = owner_token(cpu)
            if not owner:
                self._halt_error()
                return
            if pc == ENTRY:
                try:
                    path = read_path(cpu, cpu.reg_read(UC_ARM_REG_R2))
                except Exception:
                    path = None
                if path is None:
                    self.unreadable += 1
                self.observe(pc, owner, is_target(path), None, self.ticks(), self.now())
            else:
                self.observe(pc, owner, False, cpu.reg_read(UC_ARM_REG_R0), self.ticks(), self.now())
        except Exception:
            self._halt_error()

    def _halt_error(self):
        self.errors += 1
        self.halted = True
        self.open.clear()
        self.open_count = 0

    def observe(self, pc, owner, target, handle, ticks, host):
        if self.halted:
            self.dropped += 1
            return
        if pc == ENTRY:
            self.starts += 1
            if self.open_count >= self.capacity:
                self.dropped += 1
                self._halt_error()
                return
            self.open.setdefault(owner, []).append((target, ticks, host))
            self.open_count += 1
            return
        self.ends += 1
        stack = self.open.get(owner)
        if not stack:
            self.unmatched += 1
            return
        target, begin_ticks, begin_host = stack.pop()
        self.open_count -= 1
        if not stack:
            del self.open[owner]
        if target:
            if len(self.records) >= self.capacity:
                self.dropped += 1
                self._halt_error()
                return
            self.records.append({'owner_id': self.owner_ids.setdefault(owner, len(self.owner_ids)),
                                 'target_suffix': 'map/HM_LE_3d.hafp',
                                 'open_succeeded': handle != 0xffffffff,
                                 'start_ticks': begin_ticks, 'end_ticks': ticks,
                                 'host_start': begin_host, 'host_end': host})
            if self.on_target_open:
                self.on_target_open(owner, handle)

    def report(self):
        return {'scope': 'known stock target path only; no arbitrary guest paths or handle values',
                'starts': self.starts, 'ends': self.ends, 'unmatched': self.unmatched,
                'errors': self.errors, 'unreadable': self.unreadable, 'dropped': self.dropped,
                'pending': self.open_count, 'halted': self.halted, 'records': self.records}
