"""Bounded, read-only observation of a pinned stock exfat extent loop."""
from time import monotonic

from gd13my_arm import instruction
from observe_ce_dispatch import owner_token
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6

ENTRY, EXIT = 0xc02ce914, 0xc02ce9a4
OPCODES = {ENTRY: 0xe1a05000, EXIT: 0xebfff992}


class ExtentTrace:
    def __init__(self, cpu, ticks, *, threshold_s=0.05, capacity=4096, now=monotonic):
        self.cpu, self.ticks, self.now = cpu, ticks, now
        self.threshold, self.capacity = threshold_s, capacity
        self.open, self.objects, self.records = {}, {}, []
        self.starts = self.ends = self.unmatched = self.errors = self.dropped = self.open_count = 0
        self.halted = False
        self.owner_ids = {}
        self.open_context = None
        self.read_context = None
        self.profile_cluster = None
        self.profile_snapshot = None
        self.scope_observer = None

    def attach(self):
        for pc in (ENTRY, EXIT):
            self.cpu.hook_add(UC_HOOK_CODE, self._callback, begin=pc, end=pc)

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
            obj = cpu.reg_read(UC_ARM_REG_R6)
            cluster = cpu.reg_read(UC_ARM_REG_R0 if pc == ENTRY else UC_ARM_REG_R5)
            status = None if pc == ENTRY else cpu.reg_read(UC_ARM_REG_R4)
            self.observe(pc, owner, obj, cluster, status, self.ticks(), self.now())
        except Exception:
            # Never let observational errors escape into guest execution.
            self._halt_error()

    def _halt_error(self):
        self.errors += 1
        self.halted = True
        self.open.clear()
        self.open_count = 0

    def observe(self, pc, owner, obj, cluster, status, ticks, host):
        if self.halted:
            self.dropped += 1
            return
        key = owner, obj
        if pc == ENTRY:
            self.starts += 1
            if self.open_count >= self.capacity:
                self.dropped += 1
                self.halted = True
                self.open.clear()
                self.open_count = 0
                return
            context = self.open_context(owner) if self.open_context else False
            read_context = self.read_context(owner, obj) if self.read_context else {}
            owner_id = self.owner_ids.setdefault(owner, len(self.owner_ids))
            profile = (self.profile_snapshot() if self.profile_snapshot and cluster == self.profile_cluster
                       else None)
            self.open.setdefault(key, []).append((cluster, ticks, host, owner_id, context, read_context, profile))
            self.open_count += 1
            if self.scope_observer and cluster == 322478 and read_context.get('target_scope'):
                self.scope_observer()
            return
        self.ends += 1
        pending = self.open.get(key)
        if not pending:
            self.unmatched += 1
            return
        first, begin_ticks, begin_host, owner_id, context, read_context, profile = pending.pop()
        self.open_count -= 1
        if not pending:
            del self.open[key]
        if host - begin_host < self.threshold:
            return
        if len(self.records) >= self.capacity:
            self.dropped += 1
            self.halted = True
            self.open.clear()
            self.open_count = 0
            return
        number = self.objects.setdefault(key, len(self.objects))
        record = {'object_id': number, 'first_cluster': first, 'last_cluster': cluster,
                  'status': status, 'start_ticks': begin_ticks, 'end_ticks': ticks,
                  'host_start': begin_host, 'host_end': host,
                  'owner_id': owner_id, 'target_open_active': context,
                  'target_read_active': read_context.get('direct_match', False),
                  'target_fsd_read_scope': read_context.get('target_scope', False),
                  'object_delta_bytes': read_context.get('small_delta')}
        if profile is not None:
            record['phase_begin'] = profile
            record['phase_end'] = self.profile_snapshot()
        self.records.append(record)

    def report(self):
        return {'scope': 'pinned stock extent loop; active thread and anonymous object only',
                'threshold_s': self.threshold, 'starts': self.starts, 'ends': self.ends,
                'unmatched': self.unmatched, 'errors': self.errors, 'dropped': self.dropped,
                'pending': self.open_count, 'halted': self.halted, 'records': self.records}
