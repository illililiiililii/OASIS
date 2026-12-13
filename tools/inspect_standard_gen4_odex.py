"""Inspect names and direct calls in the known standard Gen4 GalReceiver DEX.

Coordinates are DEX code_item offsets and byte offsets from the first opcode.
This is a small read-only indexer, not a VM or a general ODEX disassembler.
Quickened calls stay opaque. String values are omitted unless tracing an
explicitly selected application method, never for identity-related methods.
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import re
import struct


def u16(b, i):
    return struct.unpack_from("<H", b, i)[0]


def u32(b, i):
    return struct.unpack_from("<I", b, i)[0]


def uleb(b, i):
    result = 0
    for shift in range(0, 35, 7):
        byte = b[i]
        i += 1
        result |= (byte & 127) << shift
        if byte <= 127:
            return result, i
    raise ValueError("bad ULEB128")


def width(b, p):
    op = b[p]
    if op == 0:
        tag = b[p + 1]
        if tag == 0:
            return 1
        if tag == 1:
            return 4 + u16(b, p + 2) * 2
        if tag == 2:
            return 2 + u16(b, p + 2) * 4
        if tag == 3:
            return 4 + (u16(b, p + 2) * u32(b, p + 4) + 1) // 2
        raise ValueError("unknown payload")
    if op == 0x18:
        return 5
    if (op in (3, 6, 9, 0x14, 0x17, 0x1b, 0x24, 0x25, 0x26, 0x2a, 0x2b, 0x2c) or
            0x6e <= op <= 0x72 or 0x74 <= op <= 0x78 or 0xee <= op <= 0xf0 or 0xf8 <= op <= 0xfb):
        return 3
    if (op in (2, 5, 8, 0x13, 0x15, 0x16, 0x19, 0x1a, 0x1c, 0x1f, 0x20, 0x22, 0x23, 0x29) or
            0x2d <= op <= 0x3d or 0x44 <= op <= 0x6d or 0x90 <= op <= 0xaf or
            0xd0 <= op <= 0xeb or 0xf2 <= op <= 0xf7 or 0xfc <= op <= 0xfe):
        return 2
    if (op in (1, 4, 7, 0x1d, 0x1e, 0x21, 0x27, 0x28, 0xf1) or
            0x0a <= op <= 0x12 or 0x7b <= op <= 0x8f or 0xb0 <= op <= 0xcf):
        return 1
    raise ValueError(f"unknown opcode {op:x} at {p:x}")


def read_class(b, p):
    sizes = []
    for _ in range(4):
        v, p = uleb(b, p)
        sizes.append(v)
    for _ in range(2 * sum(sizes[:2])):
        _, p = uleb(b, p)
    for count in sizes[2:]:
        idx = 0
        for _ in range(count):
            diff, p = uleb(b, p)
            _, p = uleb(b, p)
            offset, p = uleb(b, p)
            idx += diff
            yield idx, offset


class Index:
    def __init__(self, path):
        raw = path.read_bytes()
        if raw[:8] != b"dey\n036\0":
            raise ValueError("expected ODEX 036")
        start, size = struct.unpack_from("<II", raw, 8)
        b = self.b = raw[start:start + size]
        if len(b) != size or b[:8] != b"dex\n035\0" or u32(b, 32) != size:
            raise ValueError("expected complete DEX 035")

        def entries(at, step):
            n, pos = struct.unpack_from("<II", b, at)
            if pos + n * step > size:
                raise ValueError("bad header")
            return range(pos, pos + n * step, step)

        strings = []
        for p in entries(56, 4):
            _, pos = uleb(b, u32(b, p))
            strings.append(b[pos:b.index(0, pos)].decode("utf-8", "replace"))
        self.strings = strings
        types = [strings[u32(b, p)] for p in entries(64, 4)]
        self.types = types
        self.fields = [(types[u16(b, p)], strings[u32(b, p + 4)]) for p in entries(80, 8)]
        self.methods = [(types[u16(b, p)], strings[u32(b, p + 4)]) for p in entries(88, 8)]
        self.defined = {}
        self.classes = []
        for p in entries(96, 32):
            self.classes.append(types[u32(b, p)])
            off = u32(b, p + 24)
            if off:
                for i, address in read_class(b, off):
                    if self.methods[i][0] != self.classes[-1]:
                        raise ValueError("method owner differs")
                    self.defined[i] = address

    def trace(self, idx):
        b = self.b
        off = self.defined[idx]
        if not off:
            return
        start = p = off + 16
        end = p + 2 * u32(b, off + 12)
        if end > len(b):
            raise ValueError("code range")
        while p < end:
            op = b[p]
            length = 2 * width(b, p)
            if p + length > end:
                raise ValueError("bad instruction length")
            info = ""
            if op in (0x1a, 0x1b):
                i = (u16 if op == 0x1a else u32)(b, p + 2)
                value = self.strings[i]
                if len(value) < 130 and not re.search("key|cert|credential|password|secret|private", value, re.I):
                    info = repr(value)
            elif op in (0x1c, 0x1f, 0x20, 0x22, 0x23):
                info = self.types[u16(b, p + 2)]
            elif 0x52 <= op <= 0x6d:
                info = ".".join(self.fields[u16(b, p + 2)])
            elif 0x6e <= op <= 0x72 or 0x74 <= op <= 0x78:
                info = "call " + ".".join(self.methods[u16(b, p + 2)])
            elif op in (0xf8, 0xf9, 0xfa, 0xfb):
                info = f"quick slot {u16(b, p + 2)}"
            elif op in (0x13, 0x14):
                info = f"v{b[p+1]} = " + str(int.from_bytes(b[p+2:p+length], "little", signed=True))
            elif op == 0x12:
                info = f"v{b[p+1]&15} = {(b[p+1] >> 4 ^ 8) - 8}"
            elif 0x32 <= op <= 0x3d:
                info = f"branch {p-start+2*struct.unpack_from('<h',b,p+2)[0]:x}"
            yield p - start, op, b[p:p + min(12, length)].hex(), info
            p += length


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("odex", type=Path)
    parser.add_argument("--trace", help="Regex on full class descriptor and method name")
    args = parser.parse_args()
    with args.odex.open("rb") as source:
        sha = hashlib.file_digest(source, "sha256").hexdigest()
    db = Index(args.odex)
    print(sha, len(db.classes), len(db.defined))
    if not args.trace:
        print("\n".join(db.classes))
        return
    pattern = re.compile(args.trace)
    for i, p in db.defined.items():
        name = ".".join(db.methods[i])
        if pattern.search(name) and not re.search("key|cert|auth|cred|password|private|secret", name, re.I):
            print(f"{i} {p:08x} {name}")
            for pos, _, raw, info in db.trace(i):
                print(f"    {pos:04x} {raw:<12} {info}")


if __name__ == "__main__":
    main()
