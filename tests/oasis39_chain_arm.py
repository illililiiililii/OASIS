"""OASIS .061 CE6 ARM DirectDraw chain. COM boundaries only."""
from pathlib import Path
import os

import emulate_ce_usb as ce
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2
from verify_ce_ddraw_output import (
    DirectDraw, OVERLAY, PRIMARY, SURFACE, I420, FAILED, STILL_DRAWING, verify,
)

BACK = ce.RAM + 0x500
DESC = ce.RAM + 0x800


class Chain(DirectDraw):
    mode = ''
    index = 0

    def __init__(self, path):
        super().__init__(path)
        self.com(OVERLAY, {5: 'attached', 7: 'flip'})
        self.com(BACK, {2: 'release', 19: 'lock', 26: 'unlock'})
        self.history = []

    def create_surface(self, draw, desc, out, outer, *_):
        caps = self.word(desc + 100)
        if caps == 0x40:
            return super().create_surface(draw, desc, out, outer)
        assert PRIMARY in self.objects and not outer
        assert caps == 0x14 and self.word(desc+4) == 0x1027 and self.word(desc+24) == 2
        assert self.cpu.mem_read(desc+76,4) == b'UYVY'
        if self.reject_overlay:
            return FAILED
        self.objects.add(OVERLAY)
        self.put(out, OVERLAY)
        return 0

    def attached(self, instance, user, callback, *_):
        assert instance == OVERLAY and not user and BACK not in self.objects
        if self.mode == 'absent':
            return 0
        self.objects.add(BACK)
        self.put(DESC, 108)
        self.put(DESC+100, 8 if self.mode == 'front' else 2)
        # Tail-call the actual compiled enumeration callback. CANCEL=DD_OK=0.
        self.cpu.reg_write(UC_ARM_REG_R0, BACK)
        self.cpu.reg_write(UC_ARM_REG_R1, DESC)
        self.cpu.reg_write(UC_ARM_REG_R2, user)
        self.cpu.reg_write(UC_ARM_REG_PC, callback)

    def lock(self, instance, *args):
        assert instance == BACK and BACK in self.objects
        self.surface = SURFACE + 32 * ((self.index+1) % 3)
        self.history.append(self.surface)
        return super().lock(OVERLAY, *args)

    def unlock(self, instance, rect, *_):
        assert instance == BACK
        return super().unlock(OVERLAY, rect)

    def flip(self, instance, override, flags, *_):
        assert instance == OVERLAY and not (override or flags)
        assert self.calls['unlock'] == self.calls['flip']
        if self.mode == 'busy':
            return STILL_DRAWING
        if self.mode == 'lose':
            self.safe_to_present = False
        self.index += 1
        return 0


def run(path):
    a = Chain(path)
    for n in range(9):
        pixels = bytes([n+1])*8 + bytes([20,21,30,31])
        a.cpu.mem_write(I420, pixels)
        prev = bytes(a.cpu.mem_read(SURFACE + 32*(n%3), 24))
        assert a.present_status() == 1
        assert bytes(a.cpu.mem_read(SURFACE + 32*(n%3), 24)) == prev
        row = bytes([20,n+1,30,n+1,21,n+1,31,n+1])
        for offset in (0,12):
            assert bytes(a.cpu.mem_read(a.surface+offset,8)) == row
    assert a.history == [SURFACE+32,SURFACE+64,SURFACE]*3
    assert a.key_paints == a.calls['update'] == a.calls['attached'] == 1
    a.yield_output()
    assert a.lifecycle[:3] == ['hide', BACK, OVERLAY]
    for mode in ('absent','front','busy','lose','lock','unlock','pitch','bad_unlock','reject_overlay'):
        b = Chain(path)
        b.mode = mode
        b.revoke_on_lock = mode == 'lock'
        b.preempt = mode == 'unlock'
        b.bad_pitch = mode == 'pitch'
        b.bad_unlock = mode == 'bad_unlock'
        b.reject_overlay = mode == 'reject_overlay'
        assert b.present_status() != 1 and not b.objects and not b.key_paints, mode
        assert b.calls['flip'] == int(mode in ('busy','lose')), mode
    print("CE ARM chain: rotated, no front writes, released, faults passed")


if __name__ == '__main__':
    import sys
    if not __debug__:
        raise ValueError('assertions required')
    ce.FORMAT = Path(os.environ['GD13MY_HOME_EXPORTS'])
    run(Path(sys.argv[1]))
    if len(sys.argv) == 3:
        verify(Path(sys.argv[2]))
