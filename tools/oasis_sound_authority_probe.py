"""Offline pinned stock ARM getter/setter contract; no device or firmware writes."""
import argparse
import hashlib
import json
from pathlib import Path

import pefile
from unicorn import UC_ARCH_ARM, UC_MODE_ARM, Uc
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_R0

PIN = 'fab98f28e1852ecd66930951f746075a663aa028c488fd3947ffc802200c9a79'
BASE, GET, SET, STOP = 0x100000, 0x101118, 0x101108, 0x300000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dll', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    raw = args.dll.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError('not the pinned .061 LibSound')
    pe = pefile.PE(data=raw)
    if pe.OPTIONAL_HEADER.ImageBase != BASE:
        raise ValueError('unexpected preferred image base')
    exports = {e.name: BASE + e.address for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.name}
    if exports.get(b'lSoundGetSoundAuthority') != GET or exports.get(b'lSoundSetSoundAuthority') != SET:
        raise ValueError('export mismatch')
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(BASE, 0x10000)
    cpu.mem_write(BASE, pe.get_memory_mapped_image())
    cpu.mem_map(STOP, 0x1000)
    def call(pc, arg=0):
        cpu.reg_write(UC_ARM_REG_R0, arg)
        cpu.reg_write(UC_ARM_REG_LR, STOP)
        cpu.emu_start(pc, STOP, count=16)
        return cpu.reg_read(UC_ARM_REG_R0)
    rows = []
    for value in (0, 1, 9, 0x20, 0x22, 0x23, 0xffffffff, 0):
        before = call(GET)
        result = call(SET, value)
        after = call(GET)
        expected = value if value <= 0x22 else 0xffffffff
        if result != expected or after != (value if value <= 0x22 else before):
            raise AssertionError('unexpected ARM contract')
        rows.append({'input': value, 'before': before, 'set_result': result, 'after': after})
    args.out.write_text(json.dumps({'dll_sha256': PIN, 'getter': hex(GET), 'setter': hex(SET),
                                    'scope': 'isolated ARM memory, no CE runtime or phone',
                                    'rows': rows}, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(rows))


if __name__ == '__main__':
    main()
