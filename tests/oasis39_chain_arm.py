"""OASIS .061 CE6 ARM DirectDraw chain. COM boundaries only."""
from pathlib import Path
import os

import emulate_ce_usb as ce
from verify_ce_ddraw_output import Chain, BACK, OVERLAY, SURFACE, I420, verify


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
