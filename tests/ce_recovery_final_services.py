"""Read-only Launch60 cross-check in .061 XIP. No service is invoked."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import sys

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from accel_inventory import xip, tables, calls
from ce_recovery_entry import hive_value
from gd13my_recovery_preflight import ROM_SHA256
from phase1_rom import inspect_rom, expand


def audit(path):
    data = path.read_bytes()
    if sha256(data).hexdigest() != ROM_SHA256:
        raise ValueError('Wrong ROM')
    toc, read = inspect_rom(data, include_reader=True)
    modules = {r['name'].lower(): r for r in toc['contents'] if r['kind'] == 'module'}
    hive, = [r for r in toc['contents'] if r['name'] == 'default.hv']
    block = read(hive['stored_va'], hive['packed'])[0]
    if hive['packed'] != hive['unpacked']:
        block = expand(block, hive['unpacked'])
    expected = {0x30f7a: ('Launch60', 'servicesStart.exe'), 0x1f0c6: ('BusName', 'services'),
                0x1f0fe: ('Dll', 'ServicesEnum.dll'), 0x1f20a: ('Dll', 'timesvc.dll'),
                0x1f306: ('DLL', 'OBEXSrVr.dll'), 0x1f446: ('Dll', 'dcomssd.dll'),
                0x1f542: ('Dll', 'lpcd.dll')}
    values = {hex(k): hive_value(block, k, name) for k, (name, _) in expected.items()}
    assert values == {hex(k): value for k, (_, value) in expected.items()}
    core = tables(*xip(modules['coredll.dll'], read)[1:])[0]
    md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

    def check(name, api_calls, literals, branches):
        base, parts, dirs = xip(modules[name], read)
        imports = tables(parts, dirs)[1]
        edges, thunks = calls(parts, base, imports)
        names = {rva: core[ordinal][1] for rva, (dll, ordinal) in imports.items() if dll.lower() == 'coredll.dll'}
        direct = {base + src: names[thunks[dst]] for src, dst in edges if dst in thunks and thunks[dst] in names}
        assert all(direct[addr] == api for addr, api in api_calls.items())
        rva, code, _, _ = parts[0]
        start = base + rva
        for addr, label in literals.items():
            target = unpack_from('<I', code, addr - start)[0]
            assert target >= start and code.startswith((label + '\0').encode('utf-16-le'), target - start)
        for addr, instruction in branches.items():
            inst, = md.disasm(code[addr - start:addr - start + 4], addr)
            assert (inst.mnemonic, inst.op_str) == instruction, (hex(addr), inst.mnemonic, inst.op_str)
        return dict(module=name, imports=len(imports), direct={hex(k): direct[k] for k in api_calls},
                    literal_pool={hex(k): v for k, v in literals.items()}, checked_instructions=len(branches))

    start = check('servicesstart.exe', {
        0x113b0: 'RegOpenKeyExW', 0x113e8: 'RegQueryValueExW', 0x11430: 'RegCloseKey',
        0x1144c: 'ActivateDeviceEx', 0x1145c: 'ActivateDevice', 0x11478: 'SignalStarted'},
        {0x11494: 'Services', 0x11498: 'BusName'}, {
        0x11394: ('ldr', 'r1, [pc, #0xf8]'), 0x113a4: ('mov', 'r0, #0x80000002'),
        0x113b8: ('bne', '#0x11454'), 0x113bc: ('ldr', 'r7, [pc, #0xd4]'),
        0x113d0: ('mov', 'r1, r7'), 0x113f0: ('bne', '#0x1142c'), 0x113f8: ('cmp', 'r3, #1'),
        0x113fc: ('bne', '#0x1142c'), 0x11428: ('mov', 'r5, #1'), 0x11438: ('beq', '#0x11454'),
        0x1143c: ('ldr', 'r0, [pc, #0x50]'), 0x11454: ('ldr', 'r0, [pc, #0x38]'),
        0x11474: ('mov', 'r0, #0x3c')})
    bus = check('servicesenum.dll', {
        0xc02b1868: 'RegEnumKeyExW', 0xc02b24a4: 'LoadLibraryW', 0xc02b24ac: 'LoadDriver',
        0xc02b24c0: 'GetProcAddressW', 0xc02b2514: 'ActivateDeviceEx'},
        {0xc02b255c: 'Entry', 0xc02b2558: 'Dll'}, {
        0xc02b2454: ('ldr', 'r1, [pc, #0x100]'), 0xc02b2464: ('bl', '#0xc02b12a4'),
        0xc02b246c: ('beq', '#0xc02b24fc'), 0xc02b2470: ('ldr', 'r1, [pc, #0xe0]'),
        0xc02b2480: ('bl', '#0xc02b12a4'), 0xc02b2488: ('beq', '#0xc02b2444'),
        0xc02b2490: ('tst', 'r3, #4'), 0xc02b2498: ('tst', 'r3, #2'),
        0xc02b24a0: ('beq', '#0xc02b24ac'), 0xc02b24e0: ('bx', 'r3')})
    return dict(rom_sha256=ROM_SHA256, static_hive_values=values, modules=[start, bus])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rom', type=Path)
    if not __debug__:
        parser.error('Assertions required')
    print(json.dumps(audit(parser.parse_args().rom), indent=2))
