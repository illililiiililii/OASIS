"""Offline .061 AV receiver and sampled FAT traversal. No emulator, USB or disk writes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from media7_arm import Arm, END, app_files
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP
from verify_gd13my_ddi7 import read_members, inspect_rom, module_details


def receiver(vm):
    packet = 0x700000
    targets = {}
    for pc, name in ((0x208b4, 'lCommGetProtocol'), (0x2090c, 'lCommRetailMsg'),
                     (0x20958, 'lSystemSetLoadLevel')):
        slot = vm.get(pc+8+(vm.get(pc) & 0xfff))
        assert vm.imports[slot-vm.base][1] == name
        targets[name] = pc + 0x600000
        vm.put(slot, targets[name])
    for raw in ('e0021b03', 'e003950400'):
        vm.cpu.mem_write(packet, bytes.fromhex(raw)+bytes(4))
        for present in (False, True):
            logged = []
            def log(level, fmt, dev, code):
                assert vm.cpu.mem_read(fmt, 14) == '[CBase]'.encode('utf-16le')
                logged.append((dev, code, vm.get(vm.cpu.reg_read(UC_ARM_REG_SP))))
                return 0
            vm.cpu.reg_write(UC_ARM_REG_R0+1, 0x06e0)
            boundary = 0x20968 if raw == 'e0021b03' else 0x20df8
            result = vm.run(0x108a4, packet+1024, {
                targets['lCommGetProtocol']-vm.base: packet if present else 0,
                targets['lCommRetailMsg']-vm.base: log,
                targets['lSystemSetLoadLevel']-vm.base: 0,
            }, stop=boundary if present else END)
            assert vm.events[0][1][0] == 6
            assert logged == ([tuple(bytes.fromhex(raw)[i] for i in (0, 2, 3))] if present else [])
            if not present:
                assert result == 0
            if present and raw == 'e0021b03':
                assert vm.events[-1][1][0] == 3
            print(raw, present, logged, len(vm.events))


def owner_test(vm, core, read):
    # Validate the owner token before adding it to .061 dispatch observations.
    # Do not emulate kernel scheduling or treat a busy lock as an actual wait.
    section = core['sections'][0]
    base = int(section['runtime_va'],16)
    offset = 0x4002bd80 - base
    assert 0 <= offset < section['stored_bytes']-512
    vm.cpu.mem_map(0x4002b000,4096)
    vm.cpu.mem_write(0x4002bd80,read(int(section['stored_va'],16)+offset,512)[0])
    vm.cpu.mem_map(0xffffc000,4096)
    token, lock = 0x3456, 0x590000
    vm.put(0xffffc808, token)
    vm.put(lock,1)
    vm.put(lock+4,token)
    vm.run(0x4002bd80-vm.base,lock)
    assert vm.get(lock) == 2 and vm.get(lock+4) == token
    vm.run(0x4002be78-vm.base,lock)
    assert vm.get(lock) == 1 and vm.get(lock+4) == token
    vm.put(0xffffc808,0x5678)
    vm.run(0x4002bd80-vm.base,lock,stop=0x4002bdc4)
    assert vm.cpu.reg_read(UC_ARM_REG_R0) == lock+4
    assert vm.cpu.reg_read(UC_ARM_REG_R0+1) == 0x5678
    assert vm.get(lock) == 1 and vm.get(lock+4) == token
    print('same owner 1->2->1, alternate owner reaches atomic helper')


def fat(vm, directory):
    streams = read_members((directory/'BSP.hdr').read_bytes(), (directory/'BSP.spd.000').read_bytes())
    image, = (raw for _, _, raw, entry, _ in streams if entry['name'] == 'kernel')
    assert sha256(image).hexdigest() == '272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
    rom, read = inspect_rom(image, include_reader=True)
    section = module_details(next(r for r in rom['contents'] if r['name'].lower() == 'exfat.dll'), read)['sections'][0]
    v = int(section['runtime_va'], 16)
    assert (v, section['size']) == (0xc02c1000, 81665)
    vm.cpu.mem_map(v, section['stored_bytes'])
    vm.cpu.mem_write(v, read(int(section['stored_va'], 16), section['stored_bytes'])[0])
    # Bind the observed LR to the read wrapper and both exported entry points.
    mod = module_details(next(r for r in rom['contents'] if r['name'].lower() == 'exfat.dll'), read)
    symbols = {r['name']:int(mod['virtual_base'],16)+int(r['rva'],16) for r in mod['exports']}
    assert symbols['FSD_ReadFile'] == 0xc02c2418
    assert symbols['FSD_ReadFileWithSeek'] == 0xc02c24f4
    for site,target in ((0x2484,0x80c0),(0x2570,0x80c0),(0x80dc,0x13fcc),
                        (0x8100,0x7c70),(0x810c,0x13fdc),(0x7e8c,0xcfe0),(0x7f30,0xcfe0)):
        op = vm.get(0xc02c0000+site)
        assert op == 0xeb000000 | (((target-site-8)//4) & 0xffffff)
    assert vm.get(0xc02c80d8) == vm.get(0xc02c8108) == 0xe28800a0
    print('FSD read wrapper and nested lock calls matched')
    # The second XIP section is CE compressed. The stored bytes are not IAT words.
    from phase1_rom import expand
    from struct import unpack_from
    core = module_details(next(r for r in rom['contents'] if r['name'].lower() == 'coredll.dll'), read)
    names = {int(core['virtual_base'],16)+int(r['rva'],16): r['name'] for r in core['exports']}
    iat = module_details(next(r for r in rom['contents'] if r['name'].lower() == 'exfat.dll'), read)['sections'][1]
    base = int(iat['runtime_va'],16)
    assert base == 0xc02d5000
    raw = read(int(iat['stored_va'],16),iat['stored_bytes'])[0]
    decoded = expand(raw,int.from_bytes(raw[:3],'little'))
    for stub, slot, name in ((0xc02d3fcc,0xc02d5084,'EnterCriticalSection'),
                             (0xc02d3fdc,0xc02d5088,'LeaveCriticalSection')):
        assert vm.get(stub+12) == slot
        target, = unpack_from('<I',decoded,slot-base)
        assert names[target] == name
        print(hex(stub),hex(slot),hex(target),name)
    owner_test(vm,core,read)
    obj, vol, table, methods, data, word, leave = range(0x510000, 0x580000, 0x10000)
    for addr, value in ((obj+12, vol), (obj+20, data), (obj+24, vol), (vol+24, table),
                        (vol+0x40, 0xfffff), (vol+0x44, 0xffffe), (vol+0x68, 8),
                        (vol+0x34, 4096), (table, methods), (table+8, vol),
                        (methods+12, 0xc02cda68), (methods+0x38, 0xc02cd974),
                        (methods+0x40, leave)):
        vm.put(addr, value)
    for length, error in ((1, 0), (16, 0), (256, 0), (1024, 0), (16, 23)):
        vm.cpu.mem_write(obj+0x28, bytes(256))
        vm.put(obj+0x34, 2)
        vm.put(obj+0x38, 1)
        vm.put(obj+0x28, 4096)
        def lookup(_, offset, high, dest):
            assert high == 0 and offset % 4 == 0
            cluster = offset // 4
            vm.put(dest, word)
            vm.put(word, 0xf0000000 | (cluster+1 if cluster < length+1 else 0xfffffff))
            return error if cluster == length+1 else 0
        count = [0]
        def tick(*_):
            count[0] += 1
        handle = vm.cpu.hook_add(UC_HOOK_CODE, tick, begin=v, end=v+81664)
        try:
            result = vm.run(0xc02ce8f0-vm.base, obj, {
                0xc02d3fcc-vm.base: 0, 0xc02cf540-vm.base: lookup,
                leave-vm.base: 0, 0xc02d3fdc-vm.base: 0,
            }, limit=500000)
        finally:
            vm.cpu.hook_del(handle)
        assert result == error
        assert vm.events[0][1][0] == vm.events[-1][1][0] == table+0x38
        assert [va+vm.base for va, _ in vm.events] == [0xc02d3fcc]+[0xc02cf540]*length+[leave, 0xc02d3fdc]
        assert vm.get(obj+0x38) == length and vm.get(obj+0x28) == 4096*length
        print('clusters', length, 'error', result, 'instructions', count[0])


def observe(path):
    serial, = path.glob('*.serial.log')
    raw = serial.read_bytes()
    trace = serial.with_name(serial.name.replace('.serial.log', '.rear.jsonl'))
    rows = [json.loads(line) for line in trace.read_bytes().splitlines()]
    for sig, code in ((b'[E0 02 1B 03 00 0A 0A]', b'0x1b, lpData[0] 0x3'),
                      (b'[E0 03 95 04 00 0A 0A]', b'0x95, lpData[0] 0x4')):
        start = raw.find(sig)
        while start >= 0:
            after = raw.find(sig, start + 1)
            end = raw.find(b'[CBase] ImmediateMsgProc devID (0xe0) FCode ' + code, start,
                           after if after >= 0 else len(raw))
            before = [r for r in rows if r['uart'] < start]
            following = [r for r in rows if r['uart'] >= end]
            if end < 0 or not before or not following:
                print(path, sig, start, 'incomplete')
            else:
                samples = [r for r in rows if start <= r['uart'] < end]
                pcs = [int(r['pc'], 16) for r in samples]
                print(path, sig, start, end, round(following[0]['host'] - before[-1]['host'], 3),
                      len(pcs), sum(0xc02c1000 <= pc < 0xc02c1000+81665 for pc in pcs),
                      sum(0xc02cd840 <= pc < 0xc02cd8c0 for pc in pcs),
                      sum(int(r['pc'], 16) == 0x40061dec and int(r['lr'], 16) == 0x13ffc for r in samples))
            start = after


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('traces', nargs='*', type=Path)
    args = parser.parse_args()
    root = args.directory
    app, = (data for path, data in app_files((root/'APP.hdr').read_bytes(), (root/'APP.spd.000').read_bytes())
            if Path(path).stem.lower() == 'gddmedia')
    assert sha256(app).hexdigest() == '2a65681b0dd27524f08578b2c50fcd9382551736c49d8acdfbbc644a169cc2a7'
    machine = Arm(app)
    # Run the telemetry hooks against actual ARM receiver instructions. The
    # isolated VM uses flat addresses, so replace only the MMU lookup.
    import observe_ce_dispatch as observer
    from unittest.mock import patch
    from tempfile import TemporaryDirectory
    from types import SimpleNamespace
    class ReceiverFixture:
        def __init__(self, root):
            self.output = Path(root)/'probe'
            self.cpu = machine.cpu
            self.uart = SimpleNamespace(output=b'')
            self.irq_counts = {}
    with TemporaryDirectory() as tmp, patch.object(observer, 'instruction',
            lambda cpu,addr: 0x3456 if addr == 0xffffc808 else machine.get(addr)):
        fixture = observer.watch(ReceiverFixture)(tmp)
        receiver(machine)
        rows = [json.loads(line) for line in fixture.output.with_suffix('.receiver.jsonl').read_text().splitlines()]
        assert [r['protocol_available'] for r in rows if 'protocol_available' in r] == [False,True]*2
        assert len(rows) == 12 and all(r['owner'] == '0x3456' for r in rows)
        print('receiver hooks',len(rows))
    fat(machine, root)
    for folder in args.traces:
        observe(folder)
