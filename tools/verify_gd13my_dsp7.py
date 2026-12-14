"""Cross-check .061 videodev ARM requests against two C64x+ parameter builders.

No device or DSP execution. Interpret only the two straight-line scalar blocks
before calls/loops, using the local GNU disassembler described in the report.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import re
from struct import pack, unpack, unpack_from
import subprocess
from tempfile import TemporaryDirectory

import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_PC

from inspect_gd13my_dsp import inventory
from verify_gd13my_dsp_mapping import run


def payload(bridge):
    index = inventory(bridge)
    pe = pefile.PE(data=bridge, fast_load=True)
    segments = {}
    for row in index["segments"]:
        data = pe.get_data(int(row["source_va"], 16) - pe.OPTIONAL_HEADER.ImageBase, row["size_bytes"])
        segments[int(row["destination"], 16)] = data
    return segments


def words(segments, address, count):
    (start, raw), = [(s, data) for s, data in segments.items()
                     if s <= address and address + count * 4 <= s + len(data)]
    return unpack_from(f"<{count}I", raw, address - start)


def disassemble(disassembler, raw, base, start, end):
    # Use full segment including fetch packet headers, not a sliced instruction window.
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "text.bin"
        path.write_bytes(raw)
        listing = subprocess.check_output(
            [str(disassembler.resolve()), str(path), hex(base), hex(start), hex(end)], text=True)
    return listing.splitlines()


def packets(disassembler, raw, start, end):
    listing = disassemble(disassembler, raw, 0x83f07fa0, start, end)
    result = []
    for expected, line in enumerate(listing):
        address, instruction = line.split(" ", 1)
        assert int(address, 16) == start + 4 * expected
        if not instruction.startswith("|| "):
            result.append([])
        tokens = instruction.removeprefix("|| ").split()
        result[-1].append((tokens[0], tokens[-1].split(",")))
    assert sum(map(len, result)) * 4 == end - start
    return result


def interpret(code, body):
    """SP-relative model for the specific aligned little-endian blocks, no branches."""
    memory = bytearray(4096)
    memory[256:256+len(body)] = body
    regs = dict(a4=256, a6=0, b3=0, b4=1024, b15=3072)
    pending = {}
    tick = 0

    def arg(s):
        return regs[s] if s[0] in 'ab' else int(s)

    def addr(s):
        m = re.fullmatch(r"\*\+([ab]\d+)\((\d+)\)", s)
        assert m, s
        return regs[m[1]] + int(m[2])

    for packet in code:
        # SPRU732J Table 3-3. Parallel operations read pre-packet registers.
        for time in sorted(k for k in pending if k <= tick):
            regs.update(pending.pop(time))
        duration = 1
        for op, operands in packet:
            first, last = operands[0], operands[-1]
            delay = 1
            if op == 'nop':
                assert len(packet) == 1
                duration = int(first)
                continue
            if op in ('stw', 'sth', 'stb'):
                n = {'stw': 4, 'sth': 2, 'stb': 1}[op]
                offset = addr(last)
                assert offset >= regs["b15"] and offset + n <= 3076
                memory[offset:offset+n] = arg(first).to_bytes(4, "little")[:n]
                continue
            if op in ('ldw', 'ldhu'):
                n = 4 if op == 'ldw' else 2
                offset = addr(first)
                value = int.from_bytes(memory[offset:offset+n], "little")
                delay = 5
            elif op == 'mvk':
                value = arg(first)
            elif op == 'addk':
                value = arg(first) + arg(last)
            elif op == 'set':
                assert operands[1:3] == ['4', '15']
                value = arg(first) | 0xfff0
            elif op in ('or', 'and', 'add'):
                a, b = map(arg, operands[:2])
                value = {'or': a | b, 'and': a & b, 'add': a + b}[op]
            else:
                raise ValueError(op)
            target = pending.setdefault(tick + delay, {})
            assert last not in target
            target[last] = value & 0xffffffff
        tick += duration
    offset = regs["b15"] + 516
    return memory[offset:offset+32]


def verify(root, disassembler):
    if not __debug__:
        raise ValueError("Assertions required")
    assert sha256(disassembler.read_bytes()).hexdigest() == '0c13e892c1206d068dd2bf0105a63b54fba192675fbd95e58a21737e13a10272'
    segments = payload((root / "dsp_bridge.dll").read_bytes())
    assert words(segments, 0x83f0e5f0, 4) == (0x83d95310, 0x83d954f0, 0x83d95084, 0x83d951a4)
    query, init = (words(segments, a + 4 * (6 - 4), 1)[0] for a in (0x83f0e250, 0x83f0e214))
    assert (query, init) == (0x83da5aca, 0x83da5350)
    table = words(segments, 0x83ed6bc0, 21)
    assert table[:3] == (76, 0x83d3509c, 0x83d3509c)
    assert (table[4], table[8], table[14]) == (0x83e28da0, 0x83e2c6a0, 0x83e28e60)
    # Confirm the disassembly landmarks for the conditional fill and the per-slot flag.
    listing = {}
    for start, end in [(0x83d908e0, 0x83d90be8), (0x83f07fa0, 0x83f08fc8)]:
        (base, code), = [(a, b) for a, b in segments.items() if a <= start < end <= a + len(b)]
        for line in disassemble(disassembler, code, base, start, end):
            listing[int(line[:8], 16)] = line[9:]
    for pc, text in {
        0x83d90914: '24568,b5', 0x83d90918: '2211643392,b5', 0x83d90920: '1,b6',
        0x83d90926: 'b6,*+b4[b5]', 0x83d90b68: '*+b4[b7],b8', 0x83d90b98: '0x83f07fa0,b3',
        0x83d90bd2: 'b5,*+b4[b6]', 0x83f07fe4: 'b8,*+b15(40)', 0x83f07ff4: 'a8,*+b15(36)',
        0x83f08f1c: '*+b15(40),b0', 0x83f08f24: '[!b0] bnop .S1 0x83f08fc0',
        0x83f08f68: '*+b15(36),a3', 0x83f08f6c: '4224,a5', 0x83f08f70: '276824064,a5',
        0x83f08f78: 'a5,*+a3[a4]', 0x83f08fbc: '[b0] bnop .S1 0x83f08f60',
    }.items():
        assert text in listing[pc], (hex(pc), listing[pc])
    print("DSP tables and conditional fill landmarks matched. No pixel DMA executed.")
    raw = segments[0x83f07fa0]
    builders = [packets(disassembler, raw, start, end)
                for start, end in [(0x83f09780, 0x83f09890), (0x83f09000, 0x83f09120)]]
    data = (root / 'videodev.dll').read_bytes()
    assert sha256(data).hexdigest() == '8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf'
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    image = pefile.PE(data=data).get_memory_mapped_image()
    cpu.mem_map(0x10000000, (len(image)+4095) & ~4095)
    cpu.mem_write(0x10000000, image)
    obj, req, stop = 0x20000000, 0x20001000, 0x20002000
    cpu.mem_map(obj, 65536)

    def skip_log(c, *_):
        c.reg_write(UC_ARM_REG_PC, c.reg_read(UC_ARM_REG_LR))

    cpu.hook_add(UC_HOOK_CODE, skip_log, begin=0x1000e084, end=0x1000e084)
    for w, h in ((320, 240), (352, 288), (640, 360), (720, 480), (800, 480), (800, 481), (816, 480)):
        cpu.mem_write(obj, bytes(4096))
        cpu.mem_write(req, pack("<8I", 6, 0, w, h, 0, w, h, w * 2))
        cpu.mem_write(req + 0x74, pack("<I", 3))
        run(cpu, 0x1000858c, stop, obj, req, 1)
        run(cpu, 0x100094a4, 0x100096d4, obj, req, 1)
        results = []
        for i, offset in enumerate((0x18, 0x158)):
            msg = cpu.mem_read(obj + offset, 64)
            assert unpack_from("<3I", msg) == (0xb00+i, 6, 2)
            param = interpret(builders[i], msg[4:])
            results.append(unpack_from("<IHHHHIHHHHI", param))
        assert results[0] == results[1]
        width, height = (w+15) & ~15, (h+15) & ~15
        assert results[0] == (32, height, width, 1, 0, 1000, height, width,
                              5 if w*h <= 384000 else 3, 0, 0)
        print(f"{w}x{h}: both parameter blocks through +20", results[0][:9])

    # Check the argument names and layout independently of the DSP interpretation.
    for start, command in [(0x100097a4, 0x802), (0x10009838, 0x803)]:
        run(cpu, start, stop, obj, 6)
        assert cpu.reg_read(UC_ARM_REG_R0) == command
    cpu.mem_write(req, pack('<33I', *range(33)))
    run(cpu, 0x10009af8, stop, obj, req)
    assert unpack('<I', cpu.mem_read(obj + 0xfc, 4)) == (12,)
    assert unpack('<II', cpu.mem_read(obj + 0x104, 8)) == (9, 10)
    assert unpack('<I', cpu.mem_read(obj + 0x124, 4)) == (7,)
    print("Type 6 -> 0802/0803. Output PA, input PA/size and pitch copied")
    assert words(segments, 0x83f0e538, 5) == (0x83f08e68, 0x83f08e80, 0x83f08e98, 0x83f08eb0, 0x83f08ec8)
    for status, expected in [(0, 0), (0x65, 0), (0x76d, 0x80004001), (0x76e, 1), (1, 0x8007000e),
                             (4, 0x80070057), (4000, 0x80004005), (4001, 0x80004005), (4002, 0x80004005),
                             (0xffff, 0x80004005)]:
        cpu.mem_write(obj, bytes(4096))
        cpu.mem_write(obj + 0x13c, pack('<H', status))
        cpu.mem_write(obj + 0x14c, pack('<H', 41))
        cpu.mem_write(obj + 0x150, pack('<I', 0xabcde))
        run(cpu, 0x10009b68, stop, obj, req)
        assert cpu.reg_read(UC_ARM_REG_R0) == expected
        assert unpack('<I', cpu.mem_read(req+4, 4)) == (status,)
        assert unpack('<II', cpu.mem_read(req+0x38, 8)) == (0xabcde, 41)
        print(f"ARM status {status:#x} -> {expected:#x}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Directory containing original .061 videodev.dll and dsp_bridge.dll")
    parser.add_argument("disassembler", type=Path, help="Pinned local GNU tic6x-dis.exe")
    args = parser.parse_args()
    verify(args.root, args.disassembler)
