"""Read-only PC counters. No pointers to audio, images or input coordinates."""
from collections import Counter
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R3, UC_ARM_REG_R4, UC_ARM_REG_R6

# Reviewed ARM builds, selected only after validating the complete PE hashes.
# Projection loop: after successful receive, R3=channel, R4=type, R6=size.
SITES = {
    '--dev48': (0xaf64, 0x77b8, 0x868c, 0x9b90),
    '--dev49': (0xb094, 0x77b4, 0x8688, 0x9c94),
}
CLOCK_LR = 0x3a0c
CLOCK = bytes.fromhex('0c008de8b0f5ffeb4c308fe20c0093e8')
DISPATCH = bytes.fromhex('1c308de2000057e3080293e82448a0e1')


class Monitor:
    def __init__(self, profile):
        self.sites = SITES[profile]
        self.stats = Counter()
        self.run = 0
        self.bound = False

    def record(self, channel, code, length):
        # Same definition as oasis42_metrics.pcm_run. Guidance and control
        # don't break a run. Other video/music messages always do.
        if channel == 4 and code == 0 and length == 8202:
            self.run += 1
            self.stats['peak_8192_run'] = max(self.run, self.stats['peak_8192_run'])
        elif channel in (3, 4):
            self.run = 0
        if channel in (3, 4, 6):
            name = {3:'video', 4:'music', 6:'guide'}[channel]
            if code == 0 and length > 10:
                self.stats[name + '_data'] += 1
                self.stats[name + '_bytes'] += length - 10
            elif code == 0x8002:
                self.stats[name + '_stop'] += 1
        elif channel == 0 and code == 18:
            self.stats['focus_requests'] += 1

    def install(self, cpu, lr, read):
        if self.bound or lr & 4095 != CLOCK_LR & 4095 or lr < CLOCK_LR:
            return
        base = lr - CLOCK_LR
        if read(lr - 8, len(CLOCK)) != CLOCK:
            return
        if read(base + self.sites[0] - 16, len(DISPATCH)) != DISPATCH:
            return
        for name, offset in zip(('message','touch_attempt','loss_attempt','mix_attempt'), self.sites):
            pc = base + offset
            cpu.hook_add(UC_HOOK_CODE, self.event, name, begin=pc, end=pc)
        self.bound = True

    def event(self, cpu, pc, size, name):
        if name == 'message':
            self.record(cpu.reg_read(UC_ARM_REG_R3),cpu.reg_read(UC_ARM_REG_R4),
                        cpu.reg_read(UC_ARM_REG_R6))
        else:
            self.stats[name] += 1
