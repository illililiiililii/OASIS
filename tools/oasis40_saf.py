"""Passive diagnostics for the pinned .061 virtual phone. No audio output."""
from hashlib import sha256
import struct

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R4
from gd13my_guest_audio import guest_bytes, inspect_rom, module_details, translate

TEXT = '7a8a06127e5dcd687520f4183c8d07e3898e30b213946502dee7018871b84c67'


class FillTrace:
    """Peak between consecutive non-silent writes. These are time intervals,
    not frame IDs. Ring buffering and resampling may shift the signal."""
    def __init__(self, machine):
        self.machine = machine
        self.windows = []
        self.fills = self.invalid = 0
        rom, read = inspect_rom(machine.image, include_reader=True)
        driver, = [r for r in rom['contents'] if r['name'] == 'saf7730wav.dll']
        section, = [s for s in module_details(driver, read)['sections']
                    if int(s['rva'], 16) == 0x1000]
        base = int(section['stored_va'], 16)
        raw = read(base, section['size'])[0]
        delta = 0x7f8c - 0x1000
        if (sha256(raw).hexdigest() != TEXT or
                raw[delta-4:delta+8].hex() != 'd5e9ffeb044040e01c400be5'):
            raise ValueError('unrecognized SAF mixer')
        self.physical = base + delta - int(rom['address_alias_delta'], 16)
        pc = int(section['runtime_va'], 16) + delta
        machine.cpu.hook_add(UC_HOOK_CODE, self.observe, begin=pc, end=pc)

    def write(self, data):
        if len(self.windows) < 13 and any(data) and len(data) % 2 == 0:
            peak = max(struct.unpack('<%dh' % (len(data)//2), data))
            self.windows.append([self.machine.clock_ticks(), peak, 0, None])

    def observe(self, cpu, pc, size, context):
        if len(self.windows) >= 13:
            return
        code = translate(cpu, pc)
        if code is None or code.physical != self.physical:
            self.invalid += 1
            return
        begin = cpu.reg_read(UC_ARM_REG_R4)
        count = cpu.reg_read(UC_ARM_REG_R0) - begin
        if count == 0:
            return
        raw = guest_bytes(self.machine, begin, count) if 0 < count <= 8320 and not count % 2 else None
        if raw is None:
            self.invalid += 1
            return
        self.fills += 1
        if self.windows:
            window = self.windows[-1]
            window[2] += 1
            peak = max(struct.unpack('<%dh' % (count//2), raw))
            window[3] = peak if window[3] is None else max(window[3], peak)

    def report(self):
        return dict(fields=['tick', 'write_peak', 'fills', 'fill_peak'],
                    intervals=self.windows[:-1], observed=self.fills, invalid=self.invalid)
