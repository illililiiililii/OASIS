"""Read-only Gen4 GD JNI transport and microphone cross-check. Requires pyelftools and Capstone."""
import argparse
import hashlib
from pathlib import Path
import struct

import capstone as cs
from elftools.elf.elffile import ELFFile

LIB = "4fe9e99f9f343776ce6f8bc7335d40f6da1ae4c8827a2a14c5b28d5eb2d8ff3e"
# Exact Thumb ranges of interest, excluding trailing literal pools.
RANGES = (
    (0x9A950, 0x9A9F6), (0x9AA40, 0x9AA50), (0x9AB1C, 0x9AC5A),
    (0xA1D80, 0xA1E34), (0xA1ED8, 0xA1F8C),
    (0x9B178, 0x9B17C), (0x9B238, 0x9B24E), (0x9B620, 0x9B63E),
    (0x9B734, 0x9B81E), (0x9B834, 0x9B86E), (0x9B8F8, 0x9B930),
    (0x9BA18, 0x9BA4A), (0x9BA4C, 0x9BC04), (0x9BCFC, 0x9BDAA),
    (0x9BDCC, 0x9BE04), (0x9BE08, 0x9BF6C), (0x9D8A8, 0x9D98A),
    (0x9E744, 0x9E81A), (0xA388C, 0xA3968),
)


def inspect(stream, verbose):
    if hashlib.file_digest(stream, "sha256").hexdigest() != LIB:
        raise ValueError("This tool is scoped to the identified GD libautoreceiver_jni.so")
    stream.seek(0)
    elf = ELFFile(stream)
    tab = elf.get_section_by_name(".dynsym")
    names = {s["st_value"] & ~1: s.name for s in tab.iter_symbols()
             if s["st_value"] and s["st_info"]["type"] == "STT_FUNC"}
    rel = elf.get_section_by_name(".rel.plt")
    plt = elf.get_section_by_name(".plt")
    if plt["sh_size"] != 20 + 12 * rel.num_relocations():
        raise ValueError("Unexpected ARM PLT layout")
    for n, slot in enumerate(rel.iter_relocations()):
        names[plt["sh_addr"] + 20 + n * 12] = tab.get_symbol(slot["r_info_sym"]).name

    def read(va, length):
        stream.seek(next(elf.address_offsets(va, length)))
        return stream.read(length)

    decoder = cs.Cs(cs.CS_ARCH_ARM, cs.CS_MODE_THUMB)
    decoder.detail = True
    for start, end in RANGES:
        print(f"\n{start:x} {names.get(start, 'fragment')}")
        cursor = start
        for ins in decoder.disasm(read(start, end - start), start):
            cursor = ins.address + ins.size
            ref = ""
            if ins.mnemonic in ("bl", "blx") and ins.operands[0].type == cs.CS_OP_IMM:
                ref = names.get(ins.operands[0].imm, "")
            elif ins.address in (0x9B924, 0x9B764):
                va = ((ins.address + 4) & ~3) + ins.operands[1].mem.disp
                ref = f"literal {va:x} = {struct.unpack('<I', read(va, 4))[0]}"
            if ref or verbose or ins.address == 0x9B620:
                print(f"  {ins.address:x} {ins.mnemonic} {ins.op_str} {ref}".rstrip())
        if cursor != end:
            raise ValueError(f"Instruction boundary at {cursor:x} differs from {end:x}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("library", type=Path)
    cli.add_argument("--verbose", action="store_true")
    args = cli.parse_args()
    with args.library.open("rb") as source:
        inspect(source, args.verbose)
