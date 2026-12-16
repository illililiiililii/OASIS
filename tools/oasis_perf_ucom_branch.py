"""Read-only inspection of the stock navigation-start dispatch branch."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

import capstone
import pefile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('binary', type=Path, help='Local stock Application/uComH_New.exe')
    args = parser.parse_args()
    data = args.binary.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != 'be9fbee622233b65a6f6c5775cee98fa93017ccf115ab53beb181a2ca6b3c029':
        raise ValueError('Wrong stock binary SHA-256')
    pe = pefile.PE(data=data)
    base = pe.OPTIONAL_HEADER.ImageBase
    if base != 0x10000:
        raise ValueError('Unexpected PE image base')
    engine = capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
    regions = []
    for start, length in ((0x166ac, 0x80), (0x16968, 0xc4)):
        instructions = list(engine.disasm(pe.get_data(start - base, length), start))
        regions.append({'start': hex(start), 'instructions': [
            {'address': hex(ins.address), 'bytes': ins.bytes.hex(), 'instruction': ins.mnemonic + ' ' + ins.op_str}
            for ins in instructions]})
    literal_addr = struct.unpack('<I', pe.get_data(0x16a3c - base, 4))[0]
    text = pe.get_data(literal_addr - base, 128).split(b'\0')[0].decode('ascii')
    print(json.dumps({'sha256': digest, 'image_base': hex(base), 'regions': regions,
                      'app_log_literal': {'address': hex(literal_addr), 'text': text}}, indent=2))


if __name__ == '__main__':
    main()
