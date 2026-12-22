"""GD13MY .061 in-memory ARM checks. No real DLL loading, OS calls, or device access."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack
import sys

import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                               UC_ARM_REG_R3, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC)
from av10_keep import app_files, load, OEM, OFFICIAL

TMP, HOOK, END = 0x2000000, 0x2100000, 0x2200000
REG = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3]
DOC = Path(__file__).resolve().parents[1] / 'docs/research/gd13my-hardware-acceleration/oasis53'


def stock():
    pair = load(OEM / 'GD13MY')
    if tuple(sha256(x).hexdigest() for x in pair) != OFFICIAL:
        raise ValueError('unexpected factory APP')
    return {name.split('/')[-1]: data for name, data in app_files(*pair)
            if name.endswith(('.exe', '.dll'))}


class Arm:
    def __init__(self, files, name):
        data = files[name]
        pe = pefile.PE(data=data, fast_load=True)
        pe.parse_data_directories([0, 1])
        base = pe.OPTIONAL_HEADER.ImageBase
        self.api = {s.name.decode(): base + s.address for s in getattr(
            getattr(pe, 'DIRECTORY_ENTRY_EXPORT', None), 'symbols', []) if s.name}
        self.u = u = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        u.mem_map(base, (pe.OPTIONAL_HEADER.SizeOfImage + 4095) & ~4095)
        u.mem_write(base, pe.get_memory_mapped_image())
        u.mem_map(TMP, 0x40000)
        u.mem_map(HOOK, 0x10000)
        self.handlers = {}
        self.calls = Counter()
        self.edges = {}
        self.fault = None
        for dll in pe.DIRECTORY_ENTRY_IMPORT:
            for sym in dll.imports:
                key = sym.name.decode() if sym.name else dll.dll.decode().lower() + '#' + str(sym.ordinal)
                addr = HOOK + 4 * len(self.edges)
                self.edges[addr] = key
                self.put(sym.address, addr)
        pe.close()
        u.hook_add(UC_HOOK_CODE, self.callback, begin=HOOK, end=HOOK + 0xffff)

    def callback(self, u, pc, size, ctx):
        key = self.edges[pc]
        args = [u.reg_read(r) for r in REG]
        self.calls[key] += 1
        if key not in self.handlers:
            self.fault = (key, args, hex(u.reg_read(UC_ARM_REG_LR)))
            u.emu_stop()
            return
        ret = self.handlers[key](*args)
        u.reg_write(UC_ARM_REG_R0, ret & 0xffffffff)
        u.reg_write(UC_ARM_REG_PC, u.reg_read(UC_ARM_REG_LR))

    def put(self, a, n):
        self.u.mem_write(a, pack('<I', n))

    def get(self, a):
        return unpack('<I', self.u.mem_read(a, 4))[0]

    def run(self, name, *args):
        addr = self.api[name] if isinstance(name, str) else name
        u = self.u
        u.reg_write(UC_ARM_REG_SP, TMP + 0x3fff0)
        u.reg_write(UC_ARM_REG_LR, END)
        for i, r in enumerate(REG):
            u.reg_write(r, args[i] if i < len(args) else 0)
        try:
            u.emu_start(addr, END, count=5000000)
        except Exception:
            print(name, hex(u.reg_read(UC_ARM_REG_PC)), file=sys.stderr)
            raise
        if self.fault or u.reg_read(UC_ARM_REG_PC) != END:
            raise ValueError((name, self.fault, hex(u.reg_read(UC_ARM_REG_PC))))
        val = u.reg_read(REG[0])
        return val if val < 2**31 else val - 2**32

    def rx(self, fn, tag, payload):
        # This is a synthetic handler argument after framing, never a wire request.
        self.u.mem_write(TMP, bytes([0, len(payload) + 1, tag, *payload]))
        return self.run(fn, TMP)


def sound(files):
    a = Arm(files, 'LibSound.dll')
    sink = []
    def send(dest, code, size, ptr):
        assert size <= 4
        sink.append([dest, code, list(a.u.mem_read(ptr, size))])
        return status

    a.handlers.update(lCommSendData=send, lCommRetailMsg=lambda *_: 0)
    # Supply the two buffers normally allocated in the constructor.
    a.put(0x104078, TMP + 256)
    a.put(0x10407c, TMP + 272)
    result = {}
    def state():
        return [a.run('lSoundGet' + n) for n in
                ('VolumeValue', 'BTVolume', 'NaviVolume', 'FaderValue', 'BalanceValue', 'MuteValue')]
    def receive(tag, data):
        return a.rx('lSoundHandleReceivedProtocol', tag, data)
    for amp in (0, 1):
        rc = receive(0x59, [12, 0, amp << 7, 10, 10] + [0] * 7)
        assert a.run('ISoundGetAmpType') == amp
        assert state()[:5] == [12, 0, 0, 10, 10]
        rows = [['basic', rc, state()]]
        for tag, val, expect in [(0x38, 7, [7, 7, 0]), (0xd1, 18, [18, 7, 18]),
                                 (0xd6, 12, [12, 7, 18])]:
            rc = receive(tag, [val])
            assert state()[:3] == expect
            rows.append([hex(tag), rc, state()])
        before = state()
        for status in (0, -1):
            for cmd, args in [('FBCodeDirect', (8, 12)), ('FadBalCenterCode', ()),
                              ('VolumeDirectCode', (9,)), ('VolumeUpCode', ()), ('VolumeDnCode', ())]:
                ret = a.run('lSoundSend' + cmd, *args)
                assert state() == before and ret == status
                rows.append([cmd, list(args), ret, sink.pop()])
        assert rows[4][3] == [208, 165, [8, 12, 1]] and rows[5][3][-1] == [10, 10, 1]
        rc = receive(0xb5, [8, 12])
        assert state()[3:5] == [8, 12] and state()[:3] == before[:3]
        rows.append(['synthetic FB report', rc, state()])
        receive(0xb5, [10, 10])
        assert state() == before
        rows.append(['center report', state()])
        result['amp_bit_' + str(amp)] = rows
        # Reset the two CE caches between independent fixtures.
        a.put(0x1040a8, 0)
        a.put(0x1040ac, 0)
    auth = []
    for v in (1, 32, 35, 0, 34, 1):
        rc = a.run('lSoundSetSoundAuthority', v)
        auth.append([v, rc, a.run('lSoundGetSoundAuthority'), a.run('lSoundGetBeforelastMode')])
    assert auth[2][1:3] == [-1, 32] and auth[-1][2] == 1
    result.update(authority=auth, imports=a.calls)
    return result


def backup(files):
    a = Arm(files, 'LibBackup.dll')
    rows = []
    for x, y in [(1, 20), (0, 3), (2, 35), (34, 1), (1, 20)]:
        ret = a.run('lBackupSetLastMode', x, y)
        rows.append([x, y, ret] + [a.run('lBackupGetLastMode', k) for k in (0, 1, 2)])
    assert rows[0][2:] == [0, 1, 20, -1] and rows[1][2] == -1 and rows[2][2] == -2
    assert rows[0][3:] == rows[1][3:] == rows[2][3:] == rows[-1][3:]
    usb = [[n, a.run('lBackupSetUsbLastMode', n), a.run('lBackupGetUsbLastMode')]
           for n in (20, 0, 35, 34, 20)]
    assert usb == [[20, 0, 20], [0, -1, 20], [35, -1, 20], [34, 0, 34], [20, 0, 20]]
    assert not a.calls
    return dict(last=rows, usb=usb, imports=a.calls)


def system(files):
    a = Arm(files, 'LibSystem.dll')
    out = []
    a.handlers['lCommRetailMsg'] = lambda *_: 0
    for n in ('lVideoSetIlluminate', 'lVideoSetRearviewStatus', 'lVideoShowRearView', 'lVideoGetBrightDimmStatus', 'lTDMBSetVideoDimmer'):
        a.handlers[n] = lambda x, *_, key=n: out.append([key, x]) or 0
    for ordinal in (262, 263, 919, 935):
        a.handlers[f"coredll.dll#{ordinal}"] = lambda *_: 1
    trace = []
    for bits in (0, 8, 1, 5, 4, 0, 4, 0):
        rc = a.rx('lSystemHandleReceivedProtocol', 0x95, [bits, 0])
        vals = [a.run('lSystemGet' + key) for key in ('RearViewState', 'Illuminate')]
        assert vals == [(bits & 4) >> 1, bits & 1]
        if bits & 4:
            assert out[:2] == [['lVideoSetRearviewStatus', 2], ['lVideoShowRearView', 1]]
        if trace and trace[-1][2][0] and not bits & 4:
            assert ['lVideoSetRearviewStatus', 0] in out
        trace.append([bits, rc, vals, out[:]])
        out.clear()
    module = []
    for b in (0, 1, 2, 1, 0):
        rc = a.rx('lSystemHandleReceivedProtocol', 0xe0, [0xf9, 0, b])
        val = a.run('lSystemGetBTModlStatus')
        assert rc == 0x132 and val == int(b == 1)
        module.append([b, rc, val])
    return dict(trace=trace, bt_module=module, imports=a.calls)


def usb(files):
    a = Arm(files, 'LibUSB.dll')
    dst, obj, src = TMP + 80, TMP + 512, TMP + 1024
    owner = a.get(0x109b50)
    a.put(owner + 0x9c, obj)
    a.put(owner + 0x80, src)
    a.put(obj + 8, 1)
    a.put(owner + 0x68, TMP + 2048)
    a.put(TMP + 2048, 17)
    assert a.run('lUSBGetCurFileIdx') == 17
    def copy(d, s, n, _):
        assert d == dst and s == src and n == 24
        a.u.mem_write(d, bytes(a.u.mem_read(s, n)))
        return d
    def fill(d, c, n, _):
        assert d == dst and c == 0 and n == 24
        a.u.mem_write(d, bytes(n))
        return d
    a.handlers.update({'coredll.dll#1044': copy, 'coredll.dll#1047': fill,
                       'lmmCodecGetPlayStatus': lambda *_: code})
    sample = bytes(range(1, 25))
    a.u.mem_write(src, sample)
    rows = []
    for loaded, code in [(0, 1), (1, 1), (1, 2), (1, 6), (1, 7), (1, 0), (0, 1)]:
        a.put(a.get(0x110fec), loaded)
        a.u.mem_write(dst - 1, b'!' * 26)
        ret = a.run('lUSBmmGetCurFileInfo', dst)
        data = bytes(a.u.mem_read(dst - 1, 26))
        assert data[0] == data[-1] == 33
        action = {sample: 'copied', bytes(24): 'cleared', b'!' * 24: 'unchanged'}[data[1:-1]]
        rows.append([loaded, code, a.run('lUSBmmGetPlayStatus'), ret, action])
    assert rows[0][-2:] == [-1, 'unchanged'] and rows[1][-2:] == [0, 'copied']
    return dict(trace=rows, imports=a.calls)


def auxiliary(files):
    a = Arm(files, 'LibDATC.dll')
    a.put(0x106070, TMP + 512)
    a.put(0x106078, TMP + 576)
    a.u.mem_write(TMP + 576, pack('<4H', 20, 68, 25, 77))
    climate = []
    for unit in (0, 1, 0):
        a.u.mem_write(TMP + 526, bytes([unit]))
        climate.append([a.run('lDATCGet' + n) for n in ('TempUnit', 'DrTemp', 'PsTemp')])
    assert climate == [[0, 20, 25], [1, 68, 77], [0, 20, 25]]
    db = Arm(files, 'BTDB.dll')
    db.put(TMP + 4, TMP + 512)
    db.put(TMP + 516, 1)
    count = []
    for n in (0, 3, 0):
        db.put(TMP + 512 + 0xc2c, n)
        count.append(db.run('?GetRecordCount@CBTDBBase@@QAAHXZ', TMP))
    assert count == [0, 3, 0] and not db.calls
    return dict(climate=climate, synthetic_record_counts=count)


def menu_text(files):
    # Exercise two .061 stack copies only, not a command or destination database.
    a = Arm(files, 'GDdNavi.exe')
    rows = []
    for start, off, label in [(0x24fd8, 0x1834, '최근목적지'), (0x2517c, 0x18d4, '안내중지/재개')]:
        a.u.reg_write(UC_ARM_REG_SP, TMP)
        a.u.emu_start(start, start+60, count=16)
        assert a.u.reg_read(UC_ARM_REG_PC) == start+60
        observed = bytes(a.u.mem_read(TMP+off, 2*(1+len(label))))
        assert observed == (label+chr(0)).encode('utf-16le')
        rows.append([hex(start), hex(off), label])
    return rows


def bt_buttons(files):
    # Factory test dialog. No implication that a steering key sends WM_COMMAND.
    from unicorn.arm_const import UC_ARM_REG_R9, UC_ARM_REG_R11
    a = Arm(files, 'btHAbigP.exe')
    u = a.u
    sp = TMP + 0x38000
    a.put(TMP, TMP + 1024)
    u.reg_write(UC_ARM_REG_R11, TMP)
    u.reg_write(UC_ARM_REG_R9, 0x300)  # 6012c
    u.reg_write(UC_ARM_REG_SP, sp)
    buttons = []
    def window(ex, cls, name, style):
        caption = bytes(u.mem_read(name, 32)).decode('utf-16le').split(chr(0))[0]
        buttons.append([caption, a.get(sp + 20)])
        return 1
    a.handlers['coredll.dll#246'] = window
    u.emu_start(0x601b4, 0x60300, count=250)
    assert u.reg_read(UC_ARM_REG_PC) == 0x60300
    assert buttons == [[s, i] for i, s in enumerate(
        ['HKEY_CALL', 'HKEY_LCALL', 'HKEY_END', 'HKEY_LEND'], 1007)]
    for _, key in buttons:
        u.reg_write(UC_ARM_REG_R1, 0x111)
        u.reg_write(UC_ARM_REG_R2, key)
        u.emu_start(0x5f938, 0x60fac, count=60)
        assert u.reg_read(UC_ARM_REG_PC) == 0x60fac
        u.reg_write(UC_ARM_REG_SP, sp)
    assert sum(a.calls.values()) == 4
    return dict(buttons=buttons, command_target='0x60fac default', imports=a.calls)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    files = stock()
    result = {test.__name__: test(files) for test in (backup, sound, system, usb, auxiliary, bt_buttons, menu_text)}
    result['scope'] = 'stock ARM with synthetic memory, reports and import hooks only'
    print(json.dumps(result, indent=2, ensure_ascii=False))
