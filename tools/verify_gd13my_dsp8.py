"""Isolated .061 ARM boundary probes and conditional C64x+ buffer arithmetic.
No DSP, display or device emulation. Does not perform a decode.
"""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack_from

import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_PC

from verify_gd13my_dsp7 import disassemble, interpret, packets, payload, run


def probe(root, dis):
    if not __debug__:
        raise ValueError("Assertions required")
    bridge = (root / "dsp_bridge.dll").read_bytes()
    video = (root / "videodev.dll").read_bytes()
    assert sha256(bridge).hexdigest() == "4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae"
    assert sha256(video).hexdigest() == "8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf"
    assert sha256(dis.read_bytes()).hexdigest() == "0c13e892c1206d068dd2bf0105a63b54fba192675fbd95e58a21737e13a10272"
    segments = payload(bridge)
    (base, raw), = [(a, d) for a, d in segments.items() if a <= 0x83e24e20 < 0x83e252fc <= a + len(d)]
    lines = disassemble(dis, raw, base, 0x83e24e20, 0x83e252fc)
    listing = {int(s[:8], 16): s[9:] for s in lines}
    for addr, fragment in {
        0x4ea4: "*+a4(16),a4", 0x4eb8: "*+a3(20),a17", 0x4ecc: "1,a17,b24",
        0x4ed0: "*+a4(18),b1", 0x4f2c: "99,a5", 0x4f70: "[!a0] mvk .S1 480,a3",
        0x4f74: "[!b1] mvk .S2 720,b1", 0x4f80: "addad .D2 b1,6,b31",
        0x4f90: "a5,a30,a5", 0x4fb0: "addad .D1 a3,12,a4", 0x4fb8: "shr .S1 a4,1,a4",
        0x4fbc: "mpy32 .M1X a5,b31,a29", 0x4fc4: "mpy32 .M1X a4,b31,a19",
        0x5198: "b24,b2", 0x51ec: "b20,a29,b20", 0x5254: "b2,1,b2",
        0x5294: "b20,a19,b20", 0x52e8: "[b2] b .S1 0x83e251a0",
    }.items():
        assert fragment in listing[0x83e20000 + addr], hex(addr)
    builders = [packets(dis, segments[0x83f07fa0], start, end)
                for start, end in [(0x83f09780, 0x83f09890), (0x83f09000, 0x83f09120)]]
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    image = pefile.PE(data=video).get_memory_mapped_image()
    cpu.mem_map(0x10000000, (len(image)+4095) & ~4095)
    cpu.mem_write(0x10000000, image)
    obj, req, stop = 0x20000000, 0x20001000, 0x20002000
    cpu.mem_map(obj, 65536)
    compares = []

    def trace(c, pc, size, _):
        if pc == 0x1000e084:
            c.reg_write(UC_ARM_REG_PC, c.reg_read(UC_ARM_REG_LR))
        elif pc == 0x100087c4:
            compares.append((c.reg_read(UC_ARM_REG_R0+3), c.reg_read(UC_ARM_REG_R0+2)))

    cpu.hook_add(UC_HOOK_CODE, trace)
    print("input aligned ARM_compare field20 modeled_a29 a19 partial_sum")
    for w, h in [(320, 240), (352, 288), (640, 360), (720, 480), (800, 480),
                 (960, 400), (640, 600), (1024, 240), (800, 481), (816, 480),
                 (801, 479), (801, 480), (1280, 720)]:
        compares.clear()
        cpu.mem_write(obj, bytes(4096))
        cpu.mem_write(req, pack("<8I", 6, 0, w, h, 0, w, h, w*2))
        cpu.mem_write(req+0x74, pack("<I", 3))
        run(cpu, 0x1000858c, stop, obj, req, 1)
        run(cpu, 0x100094a4, 0x100096d4, obj, req, 1)
        params = [interpret(builder, cpu.mem_read(obj+offset, 60))
                  for builder, offset in zip(builders, (0x1c, 0x15c))]
        assert params[0][:24] == params[1][:24]
        H, W, field, extra = unpack_from("<4H", params[0], 16)
        assert (W, H) == ((w+15) & ~15, (h+15) & ~15)
        assert extra == 0 and compares == [(w*h, 384000)], compares
        assert field == (5 if w*h <= 384000 else 3)
        # Conditional model only. Assume valid parameter input, query mode,
        # no extra descriptors (+22 == 0) and the identified loop entry.
        a29 = (W+48)*(H+99)
        a19 = (W+48)*((H+96)//2)
        print(f"{w}x{h} {W}x{H} {compares[0][0]} {field} {a29} {a19} {(field+1)*(a29+a19)}")


def media(directory):
    from build_gd13my_diska import app_files

    data = next(d for n, d in app_files((directory / "APP.hdr").read_bytes(),
                                        (directory / "APP.spd.000").read_bytes())
                if n.lower().endswith("/libmmcodec.dll"))
    assert sha256(data).hexdigest() == "b152e2238304acd3aa2dae947a17872ec3cff7165995faa87f802d09543bbfc2"
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x100000, 0x100000)
    cpu.mem_write(0x100000, pefile.PE(data=data).get_memory_mapped_image()[:0x100000])
    cpu.mem_map(0x300000, 4096)
    outcomes = {}

    def intercept(c, pc, size, _):
        if pc in (0x108764, 0x106edc, 0x108708, 0x106f74, 0x106fd0, 0x106fa0, 0x1070d4):
            c.emu_stop()

    cpu.hook_add(UC_HOOK_CODE, intercept)
    for kind in range(1, 256):
        for audio in (0, 1, 0x3e, 0x40):
            for w in (720, 800):
                cpu.reg_write(UC_ARM_REG_R0+6, 0x300000)
                cpu.mem_write(0x30000c, pack("<III", kind, w, 480))
                cpu.mem_write(0x300030, pack("<I", audio))
                cpu.emu_start(0x106ea8, 0, count=48)
                pc = cpu.reg_read(UC_ARM_REG_PC)
                if kind in (5, 15, 16):
                    expected = 0x108764
                elif audio == 0x40:
                    expected = 0x106edc
                elif kind in (6, 9, 17):
                    expected = 0x108708
                elif not 10 <= kind <= 14 and audio in (0, 0x3e):
                    expected = 0x106f74 if not audio else 0x106fd0
                else:
                    expected = 0x106fa0 if w > 720 else 0x1070d4
                assert pc == expected, (kind, audio, w, hex(pc))
                outcomes[hex(pc)] = outcomes.get(hex(pc), 0) + 1
    print("LibMMCodec first stop", outcomes)


def camera(directory):
    from verify_gd13my_dsp_mapping import inspect_rom, module_details, read_members

    streams = read_members((directory / "BSP.hdr").read_bytes(), (directory / "BSP.spd.000").read_bytes())
    image, = (d for _, _, d, e, _ in streams if e["name"] == "kernel")
    assert sha256(image).hexdigest() == "272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e"
    rom, read = inspect_rom(image, include_reader=True)
    row, = [r for r in rom["contents"] if r["name"].lower() == "camera.dll"]
    sec = module_details(row, read)["sections"][0]
    base = int(sec["runtime_va"], 16)
    code = read(int(sec["stored_va"], 16), sec["stored_bytes"])[0]
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(base, (len(code)+4095) & ~4095)
    cpu.mem_write(base, code)
    obj, reg, out = 0x20000000, 0x20001000, 0x20002000
    cpu.mem_map(obj, 65536)
    cpu.mem_write(obj+0x3c, pack("<I", reg))
    ring, stride = 0x30000000, 1600*480
    for shift in (0, stride, 4*stride):
        cpu.mem_write(reg+0x14c, pack("<I", ring+shift))
        cpu.reg_write(UC_ARM_REG_R0+7, obj)
        run(cpu, 0xc088298c, 0xc088299c)
        offsets = []
        for i in range(4):
            cpu.mem_write(obj+0xb0, pack("<I", i))
            cpu.mem_write(obj+0xc4+12*i, pack("<I", ring+i*stride))
            cpu.reg_write(UC_ARM_REG_R0+6, obj)
            cpu.reg_write(UC_ARM_REG_R0+7, out)
            cpu.reg_write(UC_ARM_REG_R0+8, 40)
            run(cpu, 0xc08829f4, 0xc0882a20)
            offset, = unpack_from("<I", cpu.mem_read(out+8, 4))
            assert offset == ((i*stride-shift) & 0xffffffff)
            offsets.append(hex(offset))
        print("VID2 model shift", hex(shift), "camera offsets", offsets)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("dis", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    probe(args.root, args.dis)
    media(args.directory)
    camera(args.directory)
