"""PC .061 touch trace during active decode. --held replays the old tap generator.

A timeout may split one old-style held contact. Never suppress guest input,
stop the video feed or suppress a mismatch to make this test pass.
"""
import sys

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0

import oasis39_chain_guest as test


class ObservationDone(Exception):
    pass


class Stress(test.Observe):
    active_test = False
    due = index = 0

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Install before the guest translates digen_touch.dll.
        for site, tag in [(0x136c, 'spi'), (0x2abc, 'pen'), (0x2708, 'wait'), (0x270c, 'wake')]:
            addr = 0xc0840000 + site
            self.cpu.hook_add(UC_HOOK_CODE, self.watch, tag, begin=addr, end=addr)

    def submit_input(self, point, tick):
        if self.active_test:
            print('sample', tick, *point, flush=True)
        super().submit_input(point, tick)

    def log_touch(self, event):
        if self.active_test:
            self.received.append((event['action'], event['x'], event['y']))
            print('wire', self.clock_ticks(), *self.received[-1], flush=True)
        super().log_touch(event)

    def watch(self, cpu, addr, n, tag):
        if self.active_test:
            regs = (hex(cpu.reg_read(UC_ARM_REG_R0 + i)) for i in range(3))
            print(tag, self.clock_ticks(), *regs, flush=True)

    def attach(self):
        transfer = self.touch.transfer

        def spy(word):
            result = transfer(word)
            print('transfer', self.clock_ticks(), hex(word), hex(result), flush=True)
            return result

        self.touch.transfer = spy

    def queue_next_gesture(self):
        if not self.active_test:
            self.active_test = True
            self.phone_port.frames = 160
            self.attach()
            self.received = []
        now = self.clock_ticks()
        if now < self.due or not self.pointer.empty() or self.touch.pending is not None:
            return
        if self.index == 24:
            print('observation stopped before normal integration gates', flush=True)
            expected = [(a, 45 + (i % 12 + 1) * 42, 238) for i in range(24) for a in (0, 1)]
            if self.received != expected:
                raise AssertionError(('wire mismatch', self.received))
            raise ObservationDone
        self.index += 1
        x = 45 + ((self.index - 1) % 12 + 1) * 42
        print('contact', now, self.index, x, flush=True)
        if '--held' in sys.argv[3:]:
            for _ in range(12):
                self.pointer.put((x, 238, True))
            self.pointer.put((x, 238, False))
        else:
            self.tap(x, 238)
        self.due = now + 32768


if __name__ == '__main__':
    if sys.argv[3:] not in ([], ['--held']):
        raise ValueError('expected DLL virtual-chain39-<new> [--held]')
    test.Observe = Stress
    try:
        test.main(sys.argv[1], sys.argv[2], 'pcm48')
    except ObservationDone:
        print('24 single contacts, exactly 24 wire pairs')
    else:
        raise RuntimeError('exercise incomplete')
