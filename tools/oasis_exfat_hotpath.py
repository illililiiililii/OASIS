"""Read-only, hash-pinned stock exfat disassembly and import resolution."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_LITTLE_ENDIAN
from inspect_ce import inspect_rom
from phase1_rom import expand
from verify_gd13my_ddi7 import module_details

ROM_HASH = '272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
RANGES = {
    'fat32_entry': (0xc02cd840, 0xc02cd8c0),
    'sector_lookup_thunk': (0xc02cd974, 0xc02cd9a0),
    'cache_lookup': (0xc02ce3c4, 0xc02ce5b8),
    'extent_loop': (0xc02ce8f0, 0xc02ce9b8),
    'range_refresh': (0xc02ceb80, 0xc02cec1c),
    'sector_translate': (0xc02cf1f8, 0xc02cf360),
    'lookup_wrapper': (0xc02cf540, 0xc02cf58c),
    'range_cache': (0xc02d01e0, 0xc02d03cc),
    'disk_dispatch': (0xc02c8c20, 0xc02c8d1c),
}
STUBS = {
    0xc02d3fcc: 'coredll.dll!EnterCriticalSection',
    0xc02d3fdc: 'coredll.dll!LeaveCriticalSection',
    0xc02d3fac: 'coredll.dll!InterlockedDecrement',
    0xc02d3fbc: 'coredll.dll!InterlockedIncrement',
    0xc02d40fc: 'coredll.dll!Sleep',
    0xc02d3edc: 'fsdmgr.dll!FSDMGR_ReadDisk',
    0xc02d3ecc: 'fsdmgr.dll!FSDMGR_WriteDisk',
    0xc02d3efc: 'fsdmgr.dll!FSDMGR_CachedRead',
    0xc02d3eec: 'fsdmgr.dll!FSDMGR_CachedWrite',
}


def extract(path):
    image = path.read_bytes()
    if sha256(image).hexdigest() != ROM_HASH:
        raise ValueError('unexpected stock ROM hash')
    rom, read = inspect_rom(image, include_reader=True)
    contents = {entry['name'].lower(): entry for entry in rom['contents']}
    exfat = module_details(contents['exfat.dll'], read)
    code_section, data_section = exfat['sections'][:2]
    code_base, data_base = int(code_section['runtime_va'], 16), int(data_section['runtime_va'], 16)
    code = read(int(code_section['stored_va'], 16), code_section['stored_bytes'])[0]
    raw_data = read(int(data_section['stored_va'], 16), data_section['stored_bytes'])[0]
    data = expand(raw_data, int.from_bytes(raw_data[:3], 'little'))
    if (code_base, data_base) != (0xc02c1000, 0xc02d5000):
        raise ValueError('unexpected stock module layout')
    exports = {}
    for name in ('coredll.dll', 'fsdmgr.dll'):
        module = module_details(contents[name], read)
        base = int(module['virtual_base'], 16)
        for entry in module['exports']:
            exports.setdefault(base + int(entry['rva'], 16), []).append(name + '!' + str(entry['name']))
    imports = []
    for stub, expected in STUBS.items():
        offset = stub - code_base
        if unpack_from('<III', code, offset) != (0xe59fc004, 0xe59cc000, 0xe12fff1c):
            raise ValueError(f'unexpected import stub {stub:#x}')
        slot = unpack_from('<I', code, offset + 12)[0]
        target = unpack_from('<I', data, slot - data_base)[0]
        resolved = target ^ 0x40000000 if target >> 28 == 8 else target
        if expected not in exports.get(resolved, ()):
            raise ValueError(f'unexpected import for {stub:#x}')
        imports.append({'stub': hex(stub), 'slot': hex(slot), 'target': hex(target),
                        'resolved_va': hex(resolved), 'symbol': expected})
    disassembler = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
    regions = {}
    for name, (begin, end) in RANGES.items():
        chunk = code[begin - code_base:end - code_base]
        rows = [{'pc': hex(ins.address), 'bytes': ins.bytes.hex(),
                 'mnemonic': ins.mnemonic, 'operands': ins.op_str}
                for ins in disassembler.disasm(chunk, begin)]
        if len(rows) * 4 != end - begin:
            raise ValueError(f'incomplete disassembly: {name}')
        regions[name] = rows
    return {'scope': 'static stock code, no guest execution or wait-time measurement',
            'kernel_sha256': ROM_HASH, 'module_code_base': hex(code_base),
            'imports': imports, 'regions': regions}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('rom', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = extract(args.rom)
    with args.out.open('x', encoding='utf-8') as output:
        json.dump(result, output, indent=2)


if __name__ == '__main__':
    main()
