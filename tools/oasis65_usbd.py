"""Read-only .061 XIP check for the isolated event experiment."""
from struct import unpack_from
from hashlib import sha256
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_PC
from phase1_rom import inspect_rom, module_headers, expand


def usbd(image):
    rom, read = inspect_rom(image, include_reader=True)
    row = next(r for r in rom['contents'] if r['name'].lower() == 'usbd.dll')
    e, _, secs = module_headers(row, read)
    assert unpack_from('<I', e, 8)[0] == 0xc0630000
    mem = bytearray(0x10000)
    for span, rva, size, va, _, flags, _ in secs:
        if not size:
            continue
        data, _ = read(va, size if flags & 0x2000 else min(size, span))
        if flags & 0x2000:
            data = expand(data, int.from_bytes(data[:3], 'little'))
        assert rva + len(data) <= len(mem)
        mem[rva:rva+len(data)] = data
    return bytes(mem)


def invoke(mem, at, arg, calls, *, complete=0):
    # Exercise the real ARM branches. Stub OS calls and the HCD abort result.
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0, 0x20000)
    cpu.mem_write(0, mem)
    def write(addr, val):
        cpu.mem_write(addr, val.to_bytes(4, 'little'))
    write(arg, 0x4567)
    write(arg + 12, 0x11000)
    write(arg + 0x3c, complete)
    write(0x11030, 0x12000)
    def hook(c, pc, size, unused):
        calls.append((pc, c.reg_read(UC_ARM_REG_R0), c.reg_read(UC_ARM_REG_R1)))
        c.reg_write(UC_ARM_REG_R0, int(pc != 0x2ee8))
        c.reg_write(UC_ARM_REG_PC, c.reg_read(UC_ARM_REG_LR))
    for pc in (0x4e4c, 0x4994, 0x4f8c, 0x4f7c, 0x2ee8, 0x4fac, 0x4a18, 0x4d20):
        cpu.hook_add(UC_HOOK_CODE, hook, begin=pc, end=pc)
    cpu.reg_write(UC_ARM_REG_R0, arg)
    cpu.reg_write(UC_ARM_REG_SP, 0x1f000)
    cpu.reg_write(UC_ARM_REG_LR, 0x18000)
    cpu.emu_start(at, 0x18000, count=30000)
    assert cpu.reg_read(UC_ARM_REG_PC) == 0x18000
    return cpu.reg_read(UC_ARM_REG_R0)


def verify(image):
    assert sha256(image).hexdigest() == '272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
    mem = usbd(image)
    for field, entry in ((0x74,0x2848),(0x80,0x3038),(0x90,0x3c0c)):
        assert unpack_from('<I',mem,0x60d0+field)[0] == 0xc0630000+entry
    assert unpack_from('<I',mem,0x2a24)[0] == 0xc0632070
    calls = []
    assert invoke(mem, 0x2070, 0x10000, calls) == 0
    assert calls == [(0x4e4c, 0x4567, 3)]
    for done in (0,1):
        calls = []
        assert invoke(mem, 0x3038, 0x10000, [], complete=done) == done
        assert invoke(mem, 0x3c0c, 0x10000, calls, complete=done) == 1
        attempts = sum(pc == 0x2ee8 for pc, _, _ in calls)
        assert attempts == (0 if done else 1000)
        assert calls[-1][0] == 0x4d20
        print('complete', done, 'abort attempts', attempts, 'cleanup called, close returned 1')


if __name__ == '__main__':
    from oasis32_view import ROM
    if not __debug__:
        raise RuntimeError('assertions required')
    verify(ROM.read_bytes())
