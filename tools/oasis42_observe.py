"""PC-only counters for the pinned A009 PE. Never read user data or alter a register."""
from collections import Counter
from time import monotonic_ns
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2


class Bulk:
    """Time existing successful WinUSB requests. No new reads or buffering."""
    def __init__(self, port):
        self.stats = Counter()
        invoke = port.backend.invoke

        def timed(fn, *args, **kw):
            op = getattr(fn, '__name__', '')
            start = monotonic_ns()
            try:
                data = invoke(fn, *args, **kw)
            except Exception:
                if op in ('read', 'write'):
                    self.stats[op + '_failed'] += 1
                    self.stats[op + '_wait_us'] += (monotonic_ns() - start) // 1000
                raise
            if op in ('read', 'write'):
                elapsed = (monotonic_ns() - start) // 1000
                self.stats[op + '_us'] += elapsed
                if isinstance(data, int) or hasattr(data, '__len__'):
                    self.stats[op + '_bytes'] += data if isinstance(data, int) else len(data)
                self.stats[op + '_calls'] += 1
                if elapsed < 1000:
                    self.stats[op + '_lt_ms'] += 1
            return data

        port.backend.invoke = timed


class Resources:
    """Direct ARM BL call sites in i30usb only, from first UTC onward.

    Match completed calls by SP and return site, never count unknown frees as
    negative allocations. Excludes NAV, other processes, kernel and WinMM.
    """
    APIS = {0x1000:'event', 0x1030:'close', 0x1080:'file', 0x10a0:'local',
            0x10b0:'local_free', 0x1150:'heap', 0x1160:'heap_free', 0x11e0:'thread',
            0x1230:'wave_open', 0x1250:'wave_write', 0x1260:'wave_reset', 0x1280:'wave_close'}

    def __init__(self, cpu, base, pe, clock=lambda: 0):
        self.clock = clock
        self.wave = Counter()
        self.pending = {}
        self.blocks = {}
        self.handles = {}
        self.sites = Counter()
        self.base = base
        self.live = self.peak = self.calls = self.errors = self.replaced = 0
        for off in range(0x1330, 0x32000, 4):
            word = int.from_bytes(pe[off:off+4], 'little')
            if word & 0x0f000000 != 0x0b000000 or word >> 28 == 15:
                continue
            dest = off + 8 + (((word & 0xffffff) ^ 0x800000) - 0x800000)*4
            if dest in self.APIS:
                cpu.hook_add(UC_HOOK_CODE, self.finish, begin=base+off+4, end=base+off+4)
        for dest, name in self.APIS.items():
            cpu.hook_add(UC_HOOK_CODE, self.enter, name, begin=base+dest, end=base+dest)

    def enter(self, cpu, pc, size, name):
        from unicorn.arm_const import UC_ARM_REG_LR
        reg = UC_ARM_REG_R1 if name == 'local' else (
            UC_ARM_REG_R2 if name in ('heap', 'heap_free') else UC_ARM_REG_R0)
        key = cpu.reg_read(UC_ARM_REG_LR), cpu.reg_read(UC_ARM_REG_SP)
        self.pending[key] = name, cpu.reg_read(reg), self.clock()

    def finish(self, cpu, pc, size, _):
        key = pc, cpu.reg_read(UC_ARM_REG_SP)
        if key not in self.pending:
            return
        name, arg, began = self.pending.pop(key)
        ret = cpu.reg_read(UC_ARM_REG_R0)
        if name.startswith('wave_'):
            elapsed = self.clock() - began
            self.wave[name] += 1
            self.wave[name + '_ticks'] += elapsed
            self.wave[name + '_max'] = max(self.wave[name + '_max'], elapsed)
            if ret:
                self.wave[name + '_nonzero'] += 1
        elif name in ('local', 'heap'):
            self.calls += 1
            if ret:
                self.replaced += ret in self.blocks
                self.live += arg - self.blocks.get(ret, 0)
                self.blocks[ret] = arg
                self.peak = max(self.peak, self.live)
            else:
                self.errors += 1
        elif name.endswith('_free'):
            if (name == 'local_free') == (ret == 0):
                self.live -= self.blocks.pop(arg, 0)
            else:
                self.errors += 1
        elif name == 'close':
            self.sites[('closed' if ret else 'close_failed') + hex(pc-self.base-4)] += 1
            if ret:
                self.handles.pop(arg, None)
        elif ret not in (0, 0xffffffff):
            self.sites[name + hex(pc-self.base-4)] += 1
            self.handles[ret] = name

    def sample(self):
        return dict(wave=dict(self.wave), sites=dict(self.sites), blocks=len(self.blocks), live=self.live, peak=self.peak,
                    allocs=self.calls, errors=self.errors, unmatched=len(self.pending),
                    reused=self.replaced, handles=dict(Counter(self.handles.values())))
