"""Disassemble selected stock .061 XIP addresses and inventory VFP/CP15 candidates."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--astra-tools', type=Path, required=True)
    p.add_argument('--firmware', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    sys.path.insert(0, str(args.astra_tools))
    from verify_av8 import inspect_rom, module_details, read_members
    parts = read_members((args.firmware/'BSP.hdr').read_bytes(), (args.firmware/'BSP.spd.000').read_bytes())
    kernel, = (raw for _, _, raw, entry, _ in parts if entry['name'] == 'kernel')
    digest = sha256(kernel).hexdigest()
    if digest != '272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e':
        raise ValueError('unexpected kernel')
    rom, read = inspect_rom(kernel, include_reader=True)
    cs = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    cs.skipdata = True
    desired = [(0x8401fae0,0x8401fb90),(0x84022b10,0x84022b88),
               (0x84017e20,0x84017e70),(0x840131e0,0x840132d0),
               (0x8403ec88,0x8403ecf0),(0x84017e70,0x84017ef0),
               (0x840185d0,0x84018620),(0x840192f0,0x84019340),
               (0x8401fb90,0x8401fc10),(0x84022b7c,0x84022c60),
               (0x8401fc60,0x8401fd20),(0x84020a00,0x84020a90)]
    regions, candidates, references = {}, [], []
    for name in ('nk.exe', 'kernel.dll', 'coredll.dll'):
        record = next(row for row in rom['contents'] if row['name'].lower() == name)
        mod = module_details(record, read)
        for section in mod['sections']:
            va, size, stored = int(section['runtime_va'],16), section['size'], section['stored_bytes']
            if not stored or not (int(section.get('flags', '0'),16) & 0x20 if isinstance(section.get('flags'),str) else True):
                continue
            try:
                code = read(int(section['stored_va'],16), min(size,stored))[0]
            except ValueError:
                continue
            for begin,end in desired:
                if va <= begin and end <= va+len(code):
                    regions[hex(begin)] = [f'{i.address:08x} {bytes(i.bytes).hex()} {i.mnemonic} {i.op_str}'
                                           for i in cs.disasm(code[begin-va:end-va],begin)]
            for i in cs.disasm(code, va):
                op = i.op_str.lower()
                if i.mnemonic.startswith('b') and op in ('#0x8401faf8','#0x84017e78','#0x84022b34','#0x84022b50'):
                    references.append(dict(module=name,address=hex(i.address),mnemonic=i.mnemonic,target=op))
                if (i.mnemonic in ('vstmia','vldmia','vstmdb','vldmdb','vmsr','vmrs','vpush','vpop') or
                    (i.mnemonic.startswith(('mrc','mcr')) and ('c1, c0, #2' in op or 'c1, c0, 2' in op))):
                    candidates.append(dict(module=name,address=hex(i.address),bytes=bytes(i.bytes).hex(),
                                           mnemonic=i.mnemonic,operands=i.op_str))
    with args.output.open('x', encoding='utf-8') as f:
        json.dump({'kernel_sha256': digest,'regions':regions,'candidates':candidates,'direct_branches':references,
                   'coverage':'linear ARM disassembly of readable XIP sections; not a complete control-flow inventory'},f,indent=2)
        f.write('\n')


if __name__ == '__main__':
    main()
