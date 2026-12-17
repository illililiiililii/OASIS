"""Link one observed stock file context to FSD reads and extent objects.

Pointer values are kept only in memory. The observer never touches file data,
changes handles, or substitutes a guest return value.
"""
from time import monotonic

from gd13my_arm import instruction
from observe_ce_dispatch import owner_token
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R2

CREATE_HANDLE = 0xc03144c0
CLOSE = 0xc02c23b0
READ, READ_END = 0xc02c2418, 0xc02c24f0
SEEK, SEEK_END = 0xc02c24f4, 0xc02c25c4
OPCODES = {CREATE_HANDLE: 0xe1a00002, CLOSE: 0xe92d4030,
           READ: 0xe92d41f0, READ_END: 0xe12fff1e,
           SEEK: 0xe92d41f0, SEEK_END: 0xe12fff1e}


class FileReadTrace:
    def __init__(self, cpu, ticks, open_trace, *, capacity=4096, threshold_s=0.05, now=monotonic):
        self.cpu, self.ticks, self.open_trace, self.now = cpu, ticks, open_trace, now
        self.capacity, self.threshold = capacity, threshold_s
        self.pending_create, self.files, self.reads, self.records = {}, {}, {}, []
        self.starts = self.ends = self.unmatched = self.errors = self.dropped = 0
        self.create_seen = self.verified_opens = self.unverified_opens = self.target_closes = 0
        self.open_count, self.halted = 0, False

    def attach(self):
        self.open_trace.on_target_open = self.register
        for pc in OPCODES:
            self.cpu.hook_add(UC_HOOK_CODE, self._callback, begin=pc, end=pc)

    def _halt(self):
        self.errors += 1
        self.halted = True
        self.pending_create.clear()
        self.files.clear()
        self.reads.clear()
        self.open_count = 0

    def _callback(self, cpu, pc, size, _):
        if self.halted:
            return
        try:
            if size != 4 or instruction(cpu, pc) != OPCODES[pc]:
                self._halt()
                return
            owner = owner_token(cpu)
            if not owner:
                self._halt()
                return
            if pc == CREATE_HANDLE:
                if self.open_trace.target_active(owner):
                    self.capture_create(owner, cpu.reg_read(UC_ARM_REG_R2))
            elif pc == CLOSE:
                self.close(cpu.reg_read(UC_ARM_REG_R0))
            elif pc in (READ, SEEK):
                context = cpu.reg_read(UC_ARM_REG_R0)
                extent = instruction(cpu, context + 0x10) if context in self.files else None
                requested = cpu.reg_read(UC_ARM_REG_R2) if context in self.files else None
                self.begin(owner, pc, context, extent, self.ticks(), self.now(), requested)
            else:
                self.end(owner, pc, cpu.reg_read(UC_ARM_REG_R0), self.ticks(), self.now())
        except Exception:
            self._halt()

    def capture_create(self, owner, context):
        self.create_seen += 1
        self.pending_create[owner] = context if owner not in self.pending_create else -1

    def register(self, owner, handle):
        context = self.pending_create.pop(owner, None)
        if handle not in (0, 0xffffffff) and context == handle and handle not in self.files:
            if len(self.files) >= self.capacity:
                self.dropped += 1
                self._halt()
                return
            self.files[handle] = len(self.files) + self.target_closes
            self.verified_opens += 1
        else:
            self.unverified_opens += 1
            if handle in self.files:
                del self.files[handle]

    def close(self, context):
        if context in self.files:
            del self.files[context]
            self.target_closes += 1

    def begin(self, owner, kind, context, extent, ticks, host, requested=None):
        if self.open_count >= self.capacity:
            self.dropped += 1
            self._halt()
            return
        target = context in self.files and extent not in (None, 0)
        self.reads.setdefault(owner, []).append((kind, target, context, extent, ticks, host, requested))
        self.open_count += 1
        self.starts += 1

    def target_active(self, owner, extent):
        return self.context_info(owner, extent)['direct_match']

    def context_info(self, owner, extent):
        stack = self.reads.get(owner, ())
        scope = bool(stack and stack[-1][1] and stack[-1][2] in self.files)
        delta = extent - stack[-1][3] if scope else None
        return {'target_scope': scope, 'direct_match': bool(scope and delta == 0),
                'small_delta': delta if delta is not None and abs(delta) <= 65536 else None}

    def end(self, owner, pc, result, ticks, host):
        self.ends += 1
        stack = self.reads.get(owner)
        if not stack or stack[-1][0] != (READ if pc == READ_END else SEEK):
            self.unmatched += 1
            self._halt()
            return
        kind, target, _, _, begin_ticks, begin_host, requested = stack.pop()
        self.open_count -= 1
        if not stack:
            del self.reads[owner]
        if target and host - begin_host >= self.threshold:
            if len(self.records) >= self.capacity:
                self.dropped += 1
                self._halt()
                return
            self.records.append({'owner_id': self.open_trace.owner_ids.setdefault(owner, len(self.open_trace.owner_ids)),
                                 'succeeded': result != 0, 'start_ticks': begin_ticks, 'end_ticks': ticks,
                                 'host_start': begin_host, 'host_end': host,
                                 'kind': 'read' if kind == READ else 'seek-read', 'requested_bytes': requested})

    def report(self):
        return {'scope': 'known stock target file context; no raw pointer, file data or other paths',
                'create_seen': self.create_seen, 'verified_opens': self.verified_opens,
                'unverified_opens': self.unverified_opens, 'target_closes': self.target_closes,
                'starts': self.starts, 'ends': self.ends, 'unmatched': self.unmatched,
                'errors': self.errors, 'dropped': self.dropped, 'pending': self.open_count,
                'halted': self.halted, 'threshold_s': self.threshold, 'records': self.records}
