"""Read-only, bounded observation of one pinned stock FAT cache Sleep site."""
from time import monotonic
from gd13my_arm import translate, translated_instruction
from observe_ce_dispatch import owner_token
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0

CALL, RETURN = 0xc02ce4a8, 0xc02ce4ac
EXPECTED = {CALL: (0x802c64a8, 0xeb001713), RETURN: (0x802c64ac, 0xeafffff9)}


class SleepTrace:
    def __init__(self, cpu, ticks, extent, read, *, now=monotonic, capacity=128):
        self.cpu, self.ticks, self.extent, self.read, self.now = cpu, ticks, extent, read, now
        self.capacity = capacity
        self.pending, self.records = {}, []
        self.starts = self.ends = self.unmatched = self.errors = self.dropped = 0
        self.other_owner = self.mapping_checks = self.opcode_checks = self.site_checks = 0
        self.halted = False

    def attach(self):
        self.extent.scope_observer = self.validate_sites
        for pc in (CALL, RETURN):
            self.cpu.hook_add(UC_HOOK_CODE, self._callback, begin=pc, end=pc)

    def validate_sites(self):
        if self.halted:
            return
        try:
            for pc, (expected_physical, expected_opcode) in EXPECTED.items():
                mapping = translate(self.cpu, pc)
                if (not mapping or mapping.physical != expected_physical or
                        translated_instruction(self.cpu, mapping) != expected_opcode):
                    raise ValueError('target site mapping or opcode mismatch')
            self.site_checks += 1
        except Exception:
            self.errors += 1
            self.halted = True

    def _scope(self, owner):
        found = []
        for (thread, obj), stack in self.extent.open.items():
            if thread != owner:
                continue
            for frame in stack:
                if frame[0] == 322478 and frame[5].get('target_scope'):
                    if self.read.context_info(owner, obj).get('target_scope'):
                        found.append(obj)
        if len(found) > 1:
            raise ValueError('ambiguous target extent')
        return bool(found)

    def _callback(self, cpu, pc, size, _):
        if self.halted:
            return
        try:
            owner = owner_token(cpu)
            if not owner:
                raise ValueError('missing owner')
            if not self._scope(owner):
                if owner in self.pending:
                    raise ValueError('target scope disappeared while Sleep was pending')
                self.other_owner += 1
                return
            mapping = translate(cpu, pc)
            expected_physical, expected_opcode = EXPECTED[pc]
            self.mapping_checks += 1
            if size != 4 or not mapping or mapping.physical != expected_physical:
                raise ValueError('unexpected physical mapping')
            self.opcode_checks += 1
            if translated_instruction(cpu, mapping) != expected_opcode:
                raise ValueError('unexpected Sleep call or return opcode')
            if pc == CALL:
                if cpu.reg_read(UC_ARM_REG_R0) != 2000:
                    raise ValueError('unexpected Sleep argument')
                if owner in self.pending:
                    raise ValueError('nested Sleep for same owner')
                if len(self.records) + len(self.pending) >= self.capacity:
                    self.dropped += 1
                    raise ValueError('observation capacity reached')
                self.starts += 1
                self.pending[owner] = (self.ticks(), self.now())
            else:
                if owner not in self.pending:
                    self.unmatched += 1
                    raise ValueError('unmatched Sleep return')
                tick, host = self.pending.pop(owner)
                self.ends += 1
                self.records.append({'owner_id': self.extent.owner_ids.setdefault(owner, len(self.extent.owner_ids)),
                                     'start_ticks': tick, 'end_ticks': self.ticks(),
                                     'host_start': host, 'host_end': self.now(), 'sleep_ms_argument': 2000})
        except Exception:
            self.errors += 1
            self.halted = True

    def report(self):
        extent = self.extent.report()
        read = self.read.report()
        target = [row for row in extent['records'] if row['first_cluster'] == 322478
                  and row.get('target_fsd_read_scope') and row['status'] == 0]
        enclosing = ([row for row in read['records'] if row['owner_id'] == target[0]['owner_id'] and
                      row['succeeded'] and row['host_start'] <= target[0]['host_start'] and
                      row['host_end'] >= target[0]['host_end']] if len(target) == 1 else [])
        clean = lambda data: not data['halted'] and all(not data[key] for key in
                    ('errors', 'dropped', 'unmatched', 'pending'))
        valid = (not self.halted and not self.errors and not self.dropped and not self.unmatched and
                 not self.pending and self.starts == self.ends and clean(extent) and clean(read) and
                 len(target) == len(enclosing) == self.site_checks == 1 and read.get('verified_opens') == 1 and
                 self.mapping_checks == self.opcode_checks == self.starts + self.ends)
        return {'scope': 'Sleep call and return inside one pinned target read/extent; no guest mutation',
                'valid': bool(valid), 'starts': self.starts, 'ends': self.ends,
                'unmatched': self.unmatched, 'pending': len(self.pending), 'errors': self.errors,
                'dropped': self.dropped, 'other_owner_ignored': self.other_owner,
                'mapping_checks': self.mapping_checks, 'opcode_checks': self.opcode_checks,
                'target_site_checks': self.site_checks,
                'halted': self.halted, 'target_extent': target[0] if len(target) == 1 else None,
                'target_read': enclosing[0] if len(enclosing) == 1 else None,
                'records': self.records}
