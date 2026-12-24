"""Execute stock .061 DDI heap split/coalesce on abstract display offsets only."""
from pathlib import Path
from struct import pack, unpack
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_PC, UC_ARM_REG_LR
from oasis_dmb24 import DDI, checked
from verify_gd13my_dsp_mapping import run


def heap(path):
    if not __debug__:
        raise ValueError('requires assertions')
    code = checked(path, DDI)
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x1000, (len(code)+4095) & ~4095)
    cpu.mem_write(0x1000, code)
    base = 0x20000000
    cpu.mem_map(base, 65536)
    live = {base}
    stop = base+0x3000

    def allocation(c, pc, size, unused):
        # Only simulate C++ new/delete for the 24-byte linked list entries.
        value = c.reg_read(UC_ARM_REG_R0)
        if pc == 0x2f20c:
            assert value == 24
            addr = next(a for a in range(base+32, stop, 32) if a not in live)
            live.add(addr)
            c.reg_write(UC_ARM_REG_R0, addr)
        else:
            live.remove(value)
        c.reg_write(UC_ARM_REG_PC, c.reg_read(UC_ARM_REG_LR))

    for pc in (0x2f20c, 0x2f1fc):
        cpu.hook_add(UC_HOOK_CODE, allocation, begin=pc, end=pc)
    cpu.mem_write(base, pack('<6I', 0, 0, 0, 8<<20, 0, 0))

    def node(p):
        assert p in live
        return unpack('<6I', cpu.mem_read(p, 24))

    def take(size, mask=None):
        run(cpu, 0x10d84 if mask is None else 0x10e44, stop, base, size, mask or 0)
        p = cpu.reg_read(UC_ARM_REG_R0)
        if not p:
            return None
        _, _, offset, reserved, busy, pad = node(p)
        assert busy == 1 and reserved == size+pad and offset+reserved <= 8<<20
        return p, offset+pad

    def release(x):
        assert node(x[0])[4]
        run(cpu, 0x10f28, stop, x[0])

    primary = take(1600*480*2, 4095)
    assert primary == (base, 0)
    aa = [take(1600*480) for i in range(3)]
    offsets = [x[1] for x in aa]
    assert offsets == [1536000+i*768000 for i in range(3)]
    # A free 768000-byte slot followed by a busy slot must not fit 829440.
    release(aa[0])
    camera = take(1440*576, 31)
    assert camera[1] == offsets[-1]+768000
    release(camera)
    release(aa[2])
    release(aa[1])
    again = take(1440*576, 31)
    assert again[1] == offsets[0]
    release(again)
    release(primary)
    assert node(base)[:5] == (0, 0, 0, 8<<20, 0) and live == {base}
    frag = take(2)
    aligned = take(32, 31)
    assert aligned[1] == 32 and node(aligned[0])[3:] == (62, 1, 30)
    release(frag)
    release(aligned)
    assert node(base)[:5] == (0, 0, 0, 8<<20, 0) and live == {base}
    print('ARM .061 offsets:', offsets, 'busy', camera[1], 'after coalesce', again[1])


if __name__ == '__main__':
    import sys
    heap(Path(sys.argv[1]))
