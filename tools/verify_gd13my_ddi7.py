"""Execute .061 ddi.dll rotation path and camera BA0 read in isolated Unicorn RAM."""
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack

from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UC_MODE_ARM, Uc
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0

from verify_gd13my_dsp_mapping import inspect_rom, module_details, read_members, run


def audit(directory):
    if not __debug__:
        raise ValueError('Enable assertions')
    streams = read_members((directory / 'BSP.hdr').read_bytes(), (directory / 'BSP.spd.000').read_bytes())
    image, = (raw for _, _, raw, entry, _ in streams if entry['name'] == 'kernel')
    assert sha256(image).hexdigest() == '272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
    rom, read = inspect_rom(image, include_reader=True)
    rows = {r['name'].lower(): r for r in rom['contents']}
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    for name in ('ddi.dll', 'camera.dll'):
        section = module_details(rows[name], read)['sections'][0]
        base = int(section['runtime_va'], 16)
        code = read(int(section['stored_va'], 16), section['stored_bytes'])[0]
        cpu.mem_map(base, (len(code) + 4095) & ~4095)
        cpu.mem_write(base, code)

    obj, reg, stop, surface, vtable, camera = (0x20000000 + n * 4096 for n in range(6))
    cpu.mem_map(obj, 0x10000)
    cpu.mem_map(0xc091e000, 4096)

    def put(addr, value):
        cpu.mem_write(addr, pack('<I', value))

    def get(addr):
        return unpack('<I', cpu.mem_read(addr, 4))[0]

    run(cpu, 0xc08ef304, 0xc08ef314)
    assert cpu.reg_read(UC_ARM_REG_R0) == 0x48050400
    cpu.reg_write(UC_ARM_REG_R0 + 4, obj)
    run(cpu, 0xc08ef318, 0xc08ef324, reg)
    assert get(obj + 8) == reg
    put(camera + 0x3c, reg)
    put(surface, vtable)
    put(surface + 4, 10)
    for offset in (20, 24, 28):
        put(vtable + offset, stop + offset)
    enter, leave = 0xc090cef8, 0xc090cf08
    events, writes = [], []

    def hook(uc, pc, size, data):
        if pc in (enter, leave):
            assert uc.reg_read(UC_ARM_REG_R0) == obj + 0x18
            events.append(pc)
        elif pc in (stop + 20, stop + 24, stop + 28):
            assert tuple(uc.reg_read(UC_ARM_REG_R0 + n) for n in range(3)) == (surface, 90, 0)
            events.append(pc - stop)
            uc.reg_write(UC_ARM_REG_R0, {20: marker, 24: 2, 28: 3}[pc - stop])
        else:
            return
        uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

    def record(uc, access, addr, size, value, data):
        assert size == 4 and events[0] == enter and leave not in events
        writes.append(addr - reg)

    cpu.hook_add(UC_HOOK_CODE, hook)
    cpu.hook_add(UC_HOOK_MEM_WRITE, record, begin=reg, end=reg + 1023)
    for plane, addr in enumerate((0x80, 0xbc, 0x14c)):
        entry = 0xc091ee10 + plane * 28
        marker = 0x30000000 + plane * 0x1000000
        for state in range(5):
            for scenario in ('changed', 'unchanged', 'no-surface'):
                events.clear()
                writes.clear()
                put(obj + 20, state)
                put(entry + 8, surface if scenario != 'no-surface' else 0)
                put(entry + 12, 90 if scenario == 'unchanged' else 0)
                cpu.mem_write(reg, bytes(1024))
                run(cpu, 0xc08ee554, stop, obj, plane, 90)
                applied = scenario == 'changed' and state <= 2
                assert cpu.reg_read(UC_ARM_REG_R0) == int(applied or scenario != 'changed')
                assert get(entry + 12) == 90 * int(applied or scenario != 'changed')
                if not applied:
                    assert not writes
                    assert events == ([enter, leave] if scenario == 'changed' else [])
                    continue
                assert events == [enter, 24, 28, 20, 20, leave]
                steps = [addr + 16] * 2 + [addr + 32, addr + 28] if plane else [0xb0, 0xac]
                assert writes == steps + [addr, addr + 4], writes
                assert get(reg + addr) == get(reg + addr + 4) == marker
                cpu.reg_write(UC_ARM_REG_R0 + 7, camera)
                cpu.reg_write(UC_ARM_REG_R0 + 4, camera)
                run(cpu, 0xc088298c, 0xc088299c)
                assert get(camera + 0xa4) == (marker if plane == 2 else 0)
    print('PASS 45 isolated DDI cases, 9 camera reads, only VID2 marker reached camera')


if __name__ == '__main__':
    import sys
    audit(Path(sys.argv[1]))
