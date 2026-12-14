"""Probe unmodified GD13MY media branch slices. All external services are offline doubles."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack
from unicorn import Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP
from accel_inventory import file_pe, tables
from build_gd13my_diska import app_files

DOC = Path(__file__).resolve().parents[1] / 'docs/research/gd13my-hardware-acceleration'
END = 0x7ff000
FAIL = 0x80004005
MM, REQ, VID, VIEW = 0x5fd998, 0x61d520, 0x5fd988, 0x10b110


class Arm:
    def __init__(self, data):
        self.cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        self.cpu.mem_map(0x10000, 0x800000-0x10000)
        self.base, parts, directories = file_pe(data)
        _, self.imports = tables(parts, directories)
        for offset, block, _, _ in parts:
            if block and self.base+offset+len(block) <= 0x800000:
                self.cpu.mem_write(self.base+offset, block)
        self.events = []

    def get(self, addr):
        return unpack('<I', self.cpu.mem_read(addr, 4))[0]

    def put(self, addr, value):
        self.cpu.mem_write(addr, pack('<I', value))

    def run(self, offset, arg=0, returns=None, stop=END, limit=10000):
        self.events = []
        self.cpu.reg_write(UC_ARM_REG_SP, 0x7f0000)
        self.cpu.reg_write(UC_ARM_REG_LR, END)
        self.cpu.reg_write(UC_ARM_REG_R0, arg)
        def hook(uc, addr, size, _):
            regs = tuple(uc.reg_read(UC_ARM_REG_R0 + i) for i in range(4))
            self.events.append((addr-self.base, regs))
            stub = returns[addr-self.base]
            result = stub(*regs) if callable(stub) else stub
            uc.reg_write(UC_ARM_REG_R0, result)
            uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))
        hooks = [self.cpu.hook_add(UC_HOOK_CODE, hook, begin=self.base+rva, end=self.base+rva)
                 for rva in (returns or {})]
        try:
            self.cpu.emu_start(self.base+offset, stop, count=limit)
            assert self.cpu.reg_read(UC_ARM_REG_PC) == stop
        finally:
            for h in hooks:
                self.cpu.hook_del(h)
        return self.cpu.reg_read(UC_ARM_REG_R0)


def av_change(d):
    """Reconstruct recipient order and relative WM_COPYDATA stack depth."""
    vm = Arm(d['ucomh_new'])
    sent = []
    def receive(target, msg, param, data):
        assert msg == 0x4a and param == 0
        _, size, pointer = unpack('<III', vm.cpu.mem_read(data, 12))
        payload = bytes(vm.cpu.mem_read(pointer, size))
        sent.append((target, 0x7f0000-vm.cpu.reg_read(UC_ARM_REG_SP), payload.hex()))
        return 1
    vm.cpu.reg_write(UC_ARM_REG_R0+4, 0x700000)
    vm.cpu.mem_write(0x7f0008, bytes.fromhex('e0021b03'))
    vm.run(0xdd90, returns={0x4840:0, 0x5e1c:lambda obj, ident, flag, unused: ident,
                            0x284c8:receive, 0x28924:0, 0x129ac:0}, stop=0x1dee8)
    assert [target for target, _, _ in sent] == [0x60, 0x70, 0x60, 0xc9, 0xeb]
    assert sent[0][1]-sent[1][1] == 0x114
    assert [v for _, _, v in sent] == ['e0021f00'] + ['e0021b03']*4
    return sent


def micom_write(d):
    """Run the stock app packet dispatch through the COREDLL WriteFile boundary."""
    vm = Arm(d['ucomh_new'])
    assert vm.imports[vm.get(vm.base+0x28644)-vm.base][1] == 171
    obj, envelope = 0x700000, 0x704000
    # Only D8/4A and three zero arguments were printed. Length is synthetic.
    payload = bytes.fromhex('d8044a00000000')
    vm.cpu.mem_write(envelope+0x11, payload)
    vm.put(envelope+0x114, len(payload))
    attempts = []
    for handle, gated in ((0, 0), (0x2222, 1), (0x2222, 0)):
        vm.put(obj+0x500, handle)
        vm.put(obj+0x28c, gated)
        vm.cpu.reg_write(UC_ARM_REG_R0+1, envelope)
        vm.run(0x12874, obj, {0x28924: 0, 0x28638: 1})
        writes = [args[:3] for rva, args in vm.events if rva == 0x28638]
        attempts.append(len(writes))
        if writes:
            assert writes == [(handle, envelope+0x11, len(payload))]
    assert attempts == [0, 0, 1]
    return attempts


def radio_power(d):
    """Exercise synchronous dispatch boundary. No real Bluetooth, MICOM or window."""
    vm = Arm(d['ucomh_new'])
    assert vm.imports[0x34090][1] == 868
    obj, reg, arr, entry, packet = 0x700000, 0x701000, 0x702000, 0x703000, 0x704000
    vm.put(obj+0x5b4, reg)
    vm.put(reg+0xd8, 1)
    vm.put(reg+0xe0, arr)
    vm.put(arr, entry)
    vm.put(entry, 0xc9)
    vm.put(entry+0x38, 0x5678)
    vm.cpu.mem_write(packet, bytes.fromhex('e00214a5461000'))
    def send(hwnd, msg, wparam, data):
        assert (hwnd,msg,wparam) == (0x5678,0x4a,0)
        assert unpack('<III', vm.cpu.mem_read(data,12)) == (0,7,packet)
        return 0  # Return immediately, not a delivery guarantee.
    for registered, stall in [(0,False),(1,False),(1,True)]:
        vm.put(entry+0x40, registered)
        vm.cpu.reg_write(UC_ARM_REG_R0+1, packet)
        vm.cpu.reg_write(UC_ARM_REG_R0+2, 7)
        # Stub initial power and 70/60 recipients. Run the actual EB/C9 lookup and send paths.
        vm.run(0xea08, obj, {0xdf40:0, 0xd104:0, 0x4840:0, 0x284c8:send, 0xbea0:0},
               stop=vm.base+0x284c8 if stall else END)
        messages = [r[0] for a,r in vm.events if a == 0x4840]
        assert messages == [0x3e028] + ([] if registered else [0x3e04c]) + ([] if stall else [0x3e840])
        assert sum(a == 0x284c8 for a,_ in vm.events) == int(registered and not stall)
        if stall:
            send(*(vm.cpu.reg_read(UC_ARM_REG_R0+i) for i in range(4)))
    return 3


def video(d):
    media = Arm(d['gddmedia'])
    assert media.imports[0x8f7a8][1] == 'lVideoSetVideoAuthority'
    assert media.run(0x16300, stop=media.base+0x1630c) == 0x31
    assert media.cpu.reg_read(UC_ARM_REG_R0 + 3) == media.base+0x8f7a8
    display = Arm(d['libvideo'])
    assert display.imports[0xb0d8][1] == 'lmmCodecNotifyDMBState'
    display.put(0x10b0d0, 0x160000)
    display.put(VIEW+0x7c, 2)
    def notify(value, *_):
        assert value == 0 and display.get(VIEW+0x7c) == 2
        return 0
    display.run(0x112c, 0x31, {0x60000: 0, 0x61ec: notify})
    assert [a for a, _ in display.events] == [0x60000, 0x61ec] and not display.get(VIEW+0x7c)
    # UI owner 0x15 re-enters rear mode. Test authority (<2 vs >=2) and duplicate request.
    out = []
    for authority, prior, expected in [(1, 0, [0x5a40, 0x5a30, 0x16c8]),
                                        (2, 0, [0x5a30, 0x16c8]), (1, 1, [])]:
        display.put(VIEW+8, 0x15)
        display.put(VIEW+0x7c, authority)
        display.put(VIEW+0x18, prior)
        display.run(0x1148, 1, {0x60000: 0, 0x5a40: 1, 0x5a30: 1, 0x16c8: 0})
        sequence = [a for a, _ in display.events if a != 0x60000]
        assert sequence == expected and display.get(VIEW+0x18) == 1
        out.append([authority, prior, list(map(hex,sequence))])
    display.run(0x140c, 0x23)
    assert display.get(VIEW+0xe0) == 0x23
    ipod = Arm(d['libipod'])
    assert ipod.imports[0x8074][1] == 'lCommSendData'
    ipod.put(0x108074, 0x160000)
    ipod.run(0x505c, returns={0x60000: 0})
    (_, (dev, cmd, size, buf)), = ipod.events
    assert (dev, cmd, size, ipod.get(buf)) == (0xa5, 0x28, 1, 1)
    return out


def notify(d):
    rows = []
    for event, initialized, allocated, busy, handle, active in [
            (1,1,0,1,8,False), (0,0,0,1,8,False), (0,1,1,1,8,False),
            (0,1,0,0,8,True), (0,1,0,1,8,True), (0,1,0,1,0xffffffff,True)]:
        vm = Arm(d['libmmcodec'])
        for off, value in [(0x5c, initialized), (0x60, allocated), (0x284, busy)]:
            vm.put(MM+off, value)
        vm.put(VID, handle)
        vm.run(0x167d0, event, {0x26528:0, 0x265a8:0, 0x16b50:0, 0x18a1c:0, 0x197b0:0,
                                0x267b8:1, 0x26518:1, 0x1d718:0, 0x1db8c:0})
        assert vm.get(MM+0x2a4) == event
        sleeps = [r[0] for a,r in vm.events if a == 0x265a8]
        controls = [(r[1],r[2],r[3]) for a,r in vm.events if a == 0x267b8]
        assert sleeps == ([10] * 150 if active and busy else [])
        assert controls == ([(0x220804,0x1849e0,12), (0x220810,REQ,556), (0x22081c,REQ,556)]
                            if active and handle == 8 else [])
        assert [(a,r[0]) for a,r in vm.events if a in (0x1d718,0x1db8c)] == (
            [(0x1d718,MM), (0x1db8c,MM)] if active else [])
        rows.append([event, initialized, allocated, busy, hex(handle), len(sleeps), [hex(c[0]) for c in controls]])
    return rows


def codec(d):
    vm = Arm(d['libmmcodec'])
    def io(handle, code, req, size):
        assert handle == 8
        status = vm.get(vm.cpu.reg_read(UC_ARM_REG_SP))
        if code == 0x220800:
            assert size == 12 and vm.get(req+8) == 0x4c1f20
        vm.put(status, result)
        return 1
    for result in (0,FAIL):
        assert vm.run(0x28c0, returns={0x26638:8, 0x2854:0, 0x267b8:io, 0x26528:0}) == 1
        assert vm.get(VID) == 8
    assert vm.run(0x28c0, returns={0x26638:8, 0x2854:0, 0x267b8:0, 0x26528:0}) == 0
    for result, count in [(FAIL,3), (0,1), (1,1)]:
        assert vm.run(0x15a1c, REQ, {0x267b8:io, 0x26528:0}) == result
        assert [r[1:] for a,r in vm.events if a == 0x267b8] == [(0x220808,REQ,556)] * count
        assert vm.run(0x15af0, REQ, {0x267b8:io,0x26528:0}) == result
        assert [r[1:] for a,r in vm.events if a == 0x267b8] == [(0x22080c,REQ,556)]
    checks = []
    for kind in [1,6,9,10,11,12,13,14,15,17]:
        for w,h in [(320,240),(800,480)]:
            vm.cpu.mem_write(0x23859c, pack('<III',kind,w,h))
            vm.put(REQ+8,0)
            vm.put(REQ+12,0)
            # Stop at log before subsequent display setup for non-bypassed classes.
            bypass = 10 <= kind <= 14
            vm.run(0x17d08, stop=END if bypass else 0x117d54)
            assert vm.get(REQ) == kind
            assert [vm.get(REQ+8),vm.get(REQ+12)] == ([0,0] if bypass else [w,h])
            vm.run(0x1197c, 0x710000, {0x26a4c:0}, stop=0x111ea0 if bypass else 0x111aac)
            if not bypass:
                addr = vm.cpu.reg_read(UC_ARM_REG_R0)
                assert unpack('<8I', vm.cpu.mem_read(addr,32)) == (kind,0,w,h,0,w,h,w*2)
            checks.append((kind,w,h,bypass))
    return len(checks)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Requires assertions')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path, help='GD13MY folder')
    root = p.parse_args().root
    with (DOC/'inventory.tsv').open(encoding='utf-8-sig') as fh:
        expected = {r['path']:r['sha256'] for r in csv.DictReader(fh, delimiter='\t')}
    d = {}
    for path, data in app_files((root/'APP.hdr').read_bytes(),(root/'APP.spd.000').read_bytes()):
        name = Path(path).stem.lower()
        if name in ('libmmcodec', 'libvideo', 'gddmedia', 'libipod', 'ucomh_new'):
            assert sha256(data).hexdigest() == expected['DiskA'+path]
            d[name] = data
    print(json.dumps(dict(av=av_change(d), micom=micom_write(d), radio_power=radio_power(d), video=video(d), notify=notify(d), isolated_class_pairs=codec(d))))
