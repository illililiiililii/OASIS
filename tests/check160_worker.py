"""Run actual ARM paint() with fixed decoder output and instrumented CE platform calls."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory

import av
from unicorn import UC_HOOK_BLOCK
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC
from oasis_pages26_arm import compile_probe
from pc92_color import convert
from sps15 import packets
from verify_ce_vid1_matrix import decoder, planar_bytes

ROOT = Path(__file__).resolve().parents[1]
BASE = 'ce4519f72e913b3ed0511ff35b62b7beb262ab17'
END = 0x2f000


def build(current):
    with TemporaryDirectory() as d:
        for suffix in ('c', 'h'):
            path = 'src/ce/ce_aa_video.' + suffix
            data = (ROOT/path).read_bytes() if current else subprocess.check_output(
                ['git', 'show', BASE + ':' + path], cwd=ROOT)
            (Path(d)/Path(path).name).write_bytes(data)
        flags = ('-std=gnu11', '-ffunction-sections', '-fdata-sections', '-Wl,--gc-sections',
                 '-fshort-wchar', '-I'+d, '-I'+str(ROOT/'src/ce'),
                 '-I'+str(ROOT.parent/'Workspace/work/renew-26-rear-nav-check/dependencies/h264bsd/src'))
        return compile_probe((ROOT/'tests/ce_worker160.c').read_text(), flags=flags)


def run():
    if not __debug__:
        raise ValueError('checks required')
    decoder_ref = decoder()
    raw = next(planar_bytes(f) for p in packets(31, 30, 4) for f in decoder_ref.decode(av.Packet(p)))
    bgra = convert(raw)
    blank = b'\xa5' * len(bgra)
    guard = b'Z' * 128
    cases = ('normal', 'revoked', 'late', 'crop_error', 'no_picture', 'alloc_error', 'hidden')
    results = {}
    slots = 0

    def record(cpu, pc, size, data):
        nonlocal slots
        assert size > 0 and not size % 4
        slots += size // 4

    for current, key in enumerate(('baseline', 'candidate')):
        cpu, entry = build(current)
        cpu.mem_map(0x100000, 0x100000)
        cpu.mem_map(0x200000, 0x200000)
        cpu.mem_map(0x400000, 0x101000)
        cpu.hook_add(UC_HOOK_BLOCK, record)
        results[key] = {}
        for mode, case in enumerate(cases):
            slots = 0
            cpu.mem_write(0x500000, bytes(32))
            cpu.mem_write(0x100000, guard+raw+guard)
            cpu.mem_write(0x200000, guard+blank+guard)
            cpu.reg_write(UC_ARM_REG_SP, 0x2e000)
            cpu.reg_write(UC_ARM_REG_R0, mode)
            cpu.reg_write(UC_ARM_REG_LR, END)
            cpu.emu_start(entry, END, count=50_000_000)
            assert cpu.reg_read(UC_ARM_REG_PC) == END
            result = cpu.reg_read(UC_ARM_REG_R0)
            log = struct.unpack('<8I', cpu.mem_read(0x500000, 32))
            check = int(current and mode in (0, 1, 2, 5))
            converted = int(mode in (0, 2) or (mode == 1 and not current))
            shown = int(mode == 0)
            allocated = len(bgra) if converted or mode == 5 else 0
            assert result == (0xffffffff if mode in (3, 5) else shown), (case, result)
            assert log == (int(mode != 3), allocated, check, converted, shown, shown,
                           converted*384000, 0), (case, log)
            assert cpu.mem_read(0x100000, len(raw)+256) == guard+raw+guard
            assert cpu.mem_read(0x200000, len(bgra)+256) == guard+(bgra if converted else blank)+guard
            results[key][case] = dict(block_instruction_slots=slots, heap_request=allocated,
                                      displayed=shown, converted=converted)
    assert results['candidate']['revoked']['block_instruction_slots'] < results['baseline']['revoked']['block_instruction_slots']
    return dict(baseline_commit=BASE, physical=False, frame=sha256(bgra).hexdigest(), results=results)


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
