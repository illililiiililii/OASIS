"""Read-only stock ROM call-chain evidence. No firmware extraction or guest."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from inspect_ce import inspect_rom
from phase1_rom import module_details


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('kernel', type=Path)
    args = parser.parse_args()
    image = args.kernel.read_bytes()
    digest = sha256(image).hexdigest()
    if digest != '272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e':
        raise ValueError('unexpected stock ROM')
    rom, read = inspect_rom(image, include_reader=True)
    rows = {r['name']: r for r in rom['contents'] if r['name'] in ('Touch_Calib.exe', 'coredll.dll')}
    if set(rows) != {'Touch_Calib.exe', 'coredll.dll'}:
        raise ValueError('stock modules missing')
    app = module_details(rows['Touch_Calib.exe'], read)
    core = module_details(rows['coredll.dll'], read)
    exports = [e for e in core['exports'] if e['name'] == 'TouchCalibrate']
    if len(exports) != 1:
        raise ValueError('unexpected export')
    address = int(core['virtual_base'], 16) + int(exports[0]['rva'], 16)
    code, offset = read(0x84d60000, 3192)
    data, _ = read(0x84807f94, 100)
    if address != 0x40023968 or unpack_from('<I', data, 0x30)[0] != address:
        raise ValueError('call slot does not match export')
    if code[0x628:0x62c] != bytes.fromhex('aa0000eb') or code[0x8d8:0x8e8] != bytes.fromhex(
            '04c09fe500c09ce51cff2fe130200100'):
        raise ValueError('unexpected calibration call or import stub')
    dis = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    window = [{'address': hex(i.address), 'bytes': i.bytes.hex(),
               'mnemonic': i.mnemonic, 'operands': i.op_str}
              for i in dis.disasm(code[0x610:0x630], 0x11610)]
    section = next(s for s in core['sections'] if int(s['rva'],16) <= 0x13968 < int(s['rva'],16)+s['size'])
    cdata, coff = read(int(section['stored_va'],16)+0x13968-int(section['rva'],16), 32)
    core_window = [{'address': hex(i.address), 'bytes': i.bytes.hex(),
                    'mnemonic': i.mnemonic, 'operands': i.op_str}
                   for i in dis.disasm(cdata[:32], address)]
    if cdata[:28] != bytes.fromhex('04e02de514309fe5003093e5303393e50fe0a0e113ff2fe104e09de4'):
        raise ValueError('unexpected coredll dispatch')
    print(json.dumps({'scope': 'static ROM evidence, no touch execution or hardware',
                      'rom_sha256': digest, 'app_code_sha256': sha256(code).hexdigest(),
                      'app_entry_rva': app['entry_rva'], 'app_file_offset': hex(offset),
                      'app_call': '0x11628 -> 0x118d8 -> [0x12030]',
                      'import_slot_value': hex(address), 'export': exports[0],
                      'call_window': window, 'core_file_offset': hex(coff),
                      'coredll_dispatch': core_window}, indent=2))


if __name__ == '__main__':
    main()
