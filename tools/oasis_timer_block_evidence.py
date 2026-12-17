"""Extract a fixed ARM timer block from the pinned stock ROM, read-only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from capstone import CS_ARCH_ARM, CS_MODE_ARM, Cs
from inspect_ce import inspect_rom

ROM_SHA256 = '272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'


def extract(path):
    image = path.read_bytes()
    if sha256(image).hexdigest() != ROM_SHA256:
        raise ValueError('unexpected stock ROM')
    _, read = inspect_rom(image, include_reader=True)
    code, offset = read(0x8400c348, 0x28)
    if code[:4] != bytes.fromhex('f0432de9') or code[0x14:0x18] != bytes.fromhex('287093e5'):
        raise ValueError('unexpected timer block')
    wrapper, wrapper_offset = read(0x84022eb0, 0x20)
    caller, caller_offset = read(0x8401ff30, 0x1c)
    caller_loop, caller_loop_offset = read(0x8401fed4, 0x98)
    irq_switch, irq_switch_offset = read(0x84022998, 0x20)
    if wrapper[0x14:0x18] != bytes.fromhex('13ff2fe1') or caller[0x10:0x14] != bytes.fromhex('da0b00eb'):
        raise ValueError('unexpected indirect wrapper or static caller')
    def disassemble(data, address):
        return [{'address': hex(i.address), 'bytes': i.bytes.hex(),
                 'mnemonic': i.mnemonic, 'operands': i.op_str}
                for i in Cs(CS_ARCH_ARM, CS_MODE_ARM).disasm(data, address)]
    return {'rom_sha256': ROM_SHA256, 'rom_file_offset': hex(offset),
            'instructions': disassemble(code, 0x8400c348),
            'indirect_wrapper_file_offset': hex(wrapper_offset),
            'indirect_wrapper': disassemble(wrapper, 0x84022eb0),
            'possible_static_caller_file_offset': hex(caller_offset),
            'possible_static_caller': disassemble(caller, 0x8401ff30),
            'caller_loop_file_offset': hex(caller_loop_offset),
            'caller_loop': disassemble(caller_loop, 0x8401fed4),
            'irq_switch_file_offset': hex(irq_switch_offset),
            'irq_switch': disassemble(irq_switch, 0x84022998),
            'scope': 'static ROM bytes; possible caller and runtime code require independent observation'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kernel', type=Path)
    args = parser.parse_args()
    print(json.dumps(extract(args.kernel), indent=2))


if __name__ == '__main__':
    main()
