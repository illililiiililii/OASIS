"""Read-only .061 VID1 static evidence. No guest, calls into the DLL or hardware."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
import pefile

VID = '8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf'
EXPORTS = '061fc6f8451141395ffcfed0e110f238f62215d1ccb5f29a58ea83fbb1fac9c9'
# Half-open RVA ranges. Break at literal islands; no execution or path simulation.
WINDOWS = {
    'dispatch': [(0x9cd0, 0x9d64), (0x9dc0, 0x9ddc), (0x9e54, 0x9e8c), (0xa224, 0xa250)],
    'pool': [(0xacc8, 0xacec), (0xd6f0, 0xd774), (0xd518, 0xd59c)],
    'allocate': [(0xa99c, 0xa9d0), (0xd7a0, 0xd8e4)],
    'translate': [(0xb1c0, 0xb2a0), (0xa8f8, 0xa96c), (0x9af8, 0x9b44), (0xa68c, 0xa730)],
    'release': [(0xa9d4, 0xaa04), (0xd8e4, 0xd948), (0xd4d4, 0xd518), (0xd59c, 0xd640)],
    'decoder_stop': [(0x9d64, 0x9d74), (0x9da0, 0x9dc0), (0xb2a4, 0xb3a4),
                     (0xdeac, 0xdf10), (0x90ac, 0x9118), (0x8d9c, 0x8e40)],
    'close': [(0xa42c, 0xa4b0), (0xa2d0, 0xa2fc), (0xa3f4, 0xa424)],
    'teardown': [(0xae4c, 0xae64), (0xaee4, 0xaf5c), (0xa5bc, 0xa5fc),
                 (0xa7e4, 0xa878), (0xd774, 0xd7a0), (0xd640, 0xd684)],
}


def checked(path, expected):
    body = path.read_bytes()
    if sha256(body).hexdigest() != expected:
        raise ValueError(f'unexpected digest for {path.name}')
    return body


def evidence(driver, exports):
    pe = pefile.PE(data=checked(driver, VID))
    base = pe.OPTIONAL_HEADER.ImageBase
    data = pe.get_memory_mapped_image()
    names = {row['ordinal']: row['name'] for row in
             json.loads(checked(exports, EXPORTS))['modules']['coredll.dll']['exports']}
    table = {item.address: item.ordinal for dll in pe.DIRECTORY_ENTRY_IMPORT
             if dll.dll.lower() == b'coredll.dll' for item in dll.imports}
    cs = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    code = {}
    listing = {}
    calls = {}

    def word(at):
        return unpack_from('<I', data, at)[0]

    def decode(lo, hi):
        rows = list(cs.disasm(data[lo:hi], lo))
        if len(rows)*4 != hi-lo:
            raise ValueError(f'incomplete A32 window at {lo:#x}')
        return rows

    for name, ranges in WINDOWS.items():
        listing[name] = []
        for lo, hi in ranges:
            for ins in decode(lo, hi):
                rva = ins.address
                code[rva] = op = f'{ins.mnemonic} {ins.op_str}'
                extra = ''
                if ins.mnemonic == 'ldr' and '[pc, #' in ins.op_str:
                    offset = int(ins.op_str.split('#')[1].rstrip(']'), 0)
                    extra = f' = {word(rva+8+offset):#x}'
                if ins.mnemonic in ('bl', 'blne', 'bleq'):
                    target = int(ins.op_str.removeprefix('#'), 0)
                    if target >= 0xe064:
                        thunk = decode(target, target+12)
                        if [(x.mnemonic, x.op_str) for x in thunk] != [
                                ('ldr', 'ip, [pc, #4]'), ('ldr', 'ip, [ip]'), ('bx', 'ip')]:
                            raise ValueError(f'unrecognized import thunk {target:#x}')
                        slot = word(target+12)
                        ordinal = table[slot]
                        calls[rva] = names[ordinal]
                        extra = f' IAT {slot-base:#x} COREDLL #{ordinal} {names[ordinal]}'
                listing[name].append(f'{rva:04x} {op}{extra}')

    expected = {0xdee0: 'EventModify', 0xdeec: 'WaitForSingleObject',
                0xdef4: 'CloseHandle', 0xdefc: 'CloseHandle', 0xd858: 'GetCallerProcess', 0xd870: 'VirtualAllocEx',
                0xd880: 'GetCallerProcess', 0xd8a4: 'VirtualCopyEx',
                0xd8c8: 'VirtualSetAttributes', 0xd4e8: 'GetCallerProcess',
                0xd4f8: 'VirtualFreeEx', 0xa92c: 'LockPages', 0xa70c: 'DeviceIoControl',
                0xa868: 'DeviceIoControl', 0xa5d8: 'CloseHandle', 0xa498: 'InterlockedDecrement'}
    for site, name in expected.items():
        if calls.get(site) != name:
            raise ValueError((hex(site), name, calls.get(site)))
    for start, instructions in {
        0xd8cc: ['ldr r3, [r4, #0x14]', 'mov r0, #1', 'str r3, [sb]'],
        0xd920: ['bl #0xd4d4', 'mov r1, r4', 'mov r0, r5', 'bl #0xd59c', 'mov r0, #1'],
        0xd62c: ['mov r3, #0', 'str r3, [r4, #0x14]'],
        0xb1fc: ['ldr r0, [r6, #0x2c]', 'bl #0xa8f8', 'mov r3, r0', 'ldr r0, [r6, #0x20]',
                 'str r3, [r6, #0x30]', 'bl #0xa8f8', 'str r0, [r6, #0x24]'],
        0xaf18: ['mov r0, #0', 'str r0, [r5]', 'mov r3, #0x82000000',
                 'orr r1, r3, #0x800000', 'mov r2, #0xe00000', 'bl #0xa7e4'],
        0xa7f4: ['ldr r6, [r0]'],
    }.items():
        for index, op in enumerate(instructions):
            at = start+index*4
            if code[at] != op:
                raise ValueError((hex(at), op, code[at]))
    return dict(scope='static A32 only', driver_sha256=VID, exports_sha256=EXPORTS,
                imports={hex(at): name for at, name in sorted(calls.items())}, windows=listing)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--driver', type=Path,
                   default=Path('D:/gd13my-h264-neon/build/ti-codec-static/rom/videodev.dll'))
    p.add_argument('--exports', type=Path,
                   default=Path('D:/GD13MY-Dev-Interim/Tools/phase1-rom.json'))
    p.add_argument('--listing', action='store_true')
    args = p.parse_args()
    result = evidence(args.driver, args.exports)
    if not args.listing:
        result['windows'] = {k: len(rows) for k, rows in result['windows'].items()}
    print(json.dumps(result, indent=2))
