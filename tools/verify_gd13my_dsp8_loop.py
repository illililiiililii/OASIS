"""Execute the .061 DSP memory-query inner loop in isolation.

Not a DSP emulator. Interpret only the identified A1=0 path, using full
fetch packets in GNU tic6x-dis, with independent raw branch/guard checks.
"""
import argparse
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import re

from verify_gd13my_dsp7 import disassemble, payload, words


def parse(root, dis):
    bridge = (root / "dsp_bridge.dll").read_bytes()
    assert sha256(bridge).hexdigest() == "4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae"
    assert sha256(dis.read_bytes()).hexdigest() == "0c13e892c1206d068dd2bf0105a63b54fba192675fbd95e58a21737e13a10272"
    segments = payload(bridge)
    # Full-width [dst:5,src2:5,src1:5] fields and unit/opcode/parallel bits.
    for site, fields in {
        0x83e24ecc: (24, 17, 1, 0x105b),   # ADD .L2X 1,A17,B24
        0x83e24fbc: (29, 31, 5, 0x1800),   # MPY32 .M1X A5,B31,A29
        0x83e24fc4: (19, 31, 4, 0x1801),   # MPY32 .M1X A4,B31,A19
        0x83e251ec: (20, 29, 20, 0x107a),  # ADD .L2X B20,A29,B20
        0x83e25254: (2, 2, 1, 0x09c2),     # SUB .D2 B2,1,B2
        0x83e25294: (20, 19, 20, 0x107a),  # ADD .L2X B20,A19,B20
    }.items():
        word, = words(segments, site, 1)
        assert ((word >> 23) & 31, (word >> 18) & 31, (word >> 13) & 31, word & 8191) == fields
    start, end = 0x83e25188, 0x83e252fc
    (base, code), = [(a, d) for a, d in segments.items() if a <= start < end <= a + len(d)]
    ops = {}
    for line in disassemble(dis, code, base, start, end):
        addr, text = line.split(" ", 1)
        pc = int(addr, 16)
        if text.startswith("<fetch packet"):
            continue
        if not text.startswith("|| "):
            packet = []
            ops[pc] = packet
        tokens = text.removeprefix("|| ").split()
        guard = tokens.pop(0)[1:-1] if tokens[0].startswith("[") else ""
        op = tokens[0]
        args = tokens[-1].split(",")
        if op == "b" or guard:
            # The predicated opcodes in this window are full width.
            word, = words(segments, pc, 1)
            assert pc % 4 == 0
            cond = ("", "b0", "b1", "b2", "a1", "a2", "a0")[word >> 29]
            assert guard == ("!" if word & 0x10000000 else "") + cond
            if op == "b":
                assert (word & 0x7c) == 0x10
                offset = (((word >> 7) & 0x1fffff) ^ 0x100000) - 0x100000
                target = (pc & ~31) + 4 * offset
                assert target == int(args[0], 16)
        packet.append((pc, guard, op, args))
    return ops


def simulate(ops, count, external, plane0, plane1):
    """Model B24 at loop entry. Synthetic A21 and A16 addresses are distinct."""
    regs = dict(a1=0, a3=0, a7=0, a16=0x1000, a19=plane1, a21=0x2000,
                a29=plane0, b4=0, b16=0, b17=0, b20=0, b24=count)
    mem = {0x1016: external, 0x101c: 0}
    queue = defaultdict(dict)
    jump = {}
    order = list(ops)
    succ = dict(zip(order, order[1:] + [0x83e252fc]))
    pc = order[0]
    visits = []
    tick = 0

    def get(token):
        if token[0] in "ab":
            return regs[token]
        return int(token)

    def address(expr):
        m = re.fullmatch(r"\*\+([ab]\d+)\((\d+)\)", expr)
        assert m, expr
        return regs[m[1]] + int(m[2])

    while True:
        assert tick < 2048
        regs.update(queue.pop(tick, {}))
        pc = jump.pop(tick, pc)
        if pc == 0x83e252fc:
            break
        if pc == 0x83e251a0:
            visits.append(regs["b2"])
        cycles = 1
        for site, guard, op, args in ops[pc]:
            if guard and bool(get(guard.lstrip("!"))) == guard.startswith("!"):
                continue
            x, dst = args[0], args[-1]
            delay = 1
            if op == "nop":
                assert len(ops[pc]) == 1
                cycles = int(x)
                continue
            if op == "b":
                assert tick+6 not in jump
                jump[tick+6] = int(x, 16)
                continue
            if op == "stw":
                loc = address(dst)
                assert 0x2050 <= loc < 0x2200
                mem[loc] = get(x)
                continue
            if op.startswith("ld"):
                size = {"ldw": 4, "ldhu": 2, "ldbu": 1}[op]
                value = mem[address(x)] & ((1 << (size*8))-1)
                delay = 5
            elif op in ("mv", "mvk"):
                value = get(x)
            elif op == "extu":
                value = ((get(x) << int(args[1])) & 0xffffffff) >> int(args[2])
            else:
                a, b = get(x), get(args[1])
                if op == "shl":
                    value = a << b
                else:
                    value = {"add": a+b, "addaw": a+4*b, "addad": a+8*b,
                             "sub": a-b, "cmpeq": int(a == b), "cmpltu": int(a < b),
                             "or": a | b}[op]
            assert dst not in queue[tick+delay], hex(site)
            queue[tick+delay][dst] = value & 0xffffffff
        pc = succ[pc]
        tick += cycles
    assert not jump
    assert visits == list(range(count, 0, -1))
    assert regs["b2"] == 0 and regs["a31"] == count
    assert regs["b16"] == 2 * (count - external)
    assert regs["b20"] == (plane0 + plane1) * (count - external)
    assert {k: v for k, v in mem.items() if k >= 0x2000} == {
        0x2050 + i*20: plane0+plane1 for i in range(external)}
    return tick, regs["b16"], regs["b20"]


def verify(root, dis):
    if not __debug__:
        raise ValueError("Enable assertions")
    ops = parse(root, dis)
    for field, y, uv in ((5, 490992, 244224), (3, 500256, 248832)):
        for extra in range(field+2):
            result = simulate(ops, field+1, extra, y, uv)
            print("field20, +22, modeled cycles, delta B16/B20", field, extra, *result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("dis", type=Path)
    args = parser.parse_args()
    verify(args.root, args.dis)
