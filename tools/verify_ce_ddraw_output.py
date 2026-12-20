"""Exercise the compiled CE6 DirectDraw provider with SDK-layout COM doubles."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
import struct
from tempfile import TemporaryDirectory

import pefile
from unicorn.arm_const import UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC, UC_ARM_REG_R1, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R2

from emulate_ce_usb import Machine, RAM


WINDOW = 11
DRAW, PRIMARY, OVERLAY = (RAM + offset for offset in (0x100, 0x200, 0x300))
GEOMETRY, I420, SURFACE = (RAM + offset for offset in (0x1000, 0x1100, 0x1200))
SURFACE_LOST = 0x887601C2
STILL_DRAWING = 0x8876021C
FAILED = 0x80004005


class DirectDraw(Machine):
    teardown = ['hide', OVERLAY, PRIMARY, DRAW]
    span = 24

    def __init__(self, path):
        super().__init__(path, rom_evidence=getattr(path, "rom_evidence", None))
        imports = next(item for item in self.pe.DIRECTORY_ENTRY_IMPORT if item.dll.lower() == b'ddraw.dll')
        create, = imports.imports
        self.put(create.address, self.hook('create_draw'))
        # Slots and descriptor fields come from the CE 6.0 ARMv4I ddraw.h.
        self.com(DRAW, {2: 'release', 5: 'create_surface', 17: 'cooperative'})
        self.com(PRIMARY, {2: 'release'})
        self.com(OVERLAY, {2: 'release', 19: 'lock', 26: 'unlock', 27: 'update'})
        self.exports = {symbol.name.decode(): symbol.address for symbol in self.pe.DIRECTORY_ENTRY_EXPORT.symbols}
        self.safety = self.hook('safe')
        self.safe_to_present = True
        self.revoke_on_lock = False
        self.lose_surface = self.bad_pitch = self.bad_unlock = self.reject_show = self.preempt = False
        self.short_surface = self.reject_overlay = False
        self.reject_key = False
        self.key_paints = 0
        self.busy = False
        self.objects = set()
        self.lifecycle = []
        self.width, self.height, self.pitch = 4, 2, 12
        self.surface = SURFACE
        self.cpu.mem_write(GEOMETRY, struct.pack('<6I', 4, 2, 0, 0, 4, 2))
        self.cpu.mem_write(I420, bytes(range(8)) + b'\x10\x11\x20\x21')
        self.cpu.mem_write(SURFACE, b'\xa5' * 24)
        setattr(self, '__rt_udiv', self.divide)

    def com(self, instance, methods):
        table = instance + 0x10
        self.put(instance, table)
        for index, name in methods.items():
            self.put(table + index * 4, self.hook(name))

    def present(self):
        return self.run(self.exports['I30DdrawPresent'], (WINDOW, GEOMETRY, I420, self.safety, 0))

    def present_status(self):
        return self.run(self.exports['I30DdrawPresentStatus'], (WINDOW, GEOMETRY, I420, self.safety, 0, 0))

    def yield_output(self):
        self.run(self.exports['I30DdrawYield'], (WINDOW,))
        assert not self.objects

    def create_draw(self, adapter, out, outer, *_):
        assert not (adapter or outer) and DRAW not in self.objects
        self.objects.add(DRAW)
        self.put(out, DRAW)
        return 0

    def cooperative(self, draw, window, flags, *_):
        assert (draw, window, flags) == (DRAW, WINDOW, 0)
        return 0

    def create_surface(self, draw, desc, out, outer, *_):
        assert draw == DRAW and not outer
        caps = self.word(desc + 100)
        if caps == 0x40:
            surface = PRIMARY
        else:
            assert caps == 0x110 and PRIMARY in self.objects
            assert self.word(desc + 76) == int.from_bytes(b'UYVY', 'little')
            if self.reject_overlay:
                return FAILED
            surface = OVERLAY
        assert surface not in self.objects
        self.objects.add(surface)
        self.put(out, surface)
        return 0

    def release(self, instance, *_):
        self.lifecycle.append(instance)
        self.objects.remove(instance)
        return 0

    def GetClientRect(self, window, rect, *_):
        assert window == WINDOW
        self.cpu.mem_write(rect, struct.pack('<4i', 0, 0, 800, 480))
        return 1

    def ClientToScreen(self, window, _point, *_):
        assert window == WINDOW
        return 1

    def GetDCEx(self, window, region, flags, *_):
        assert (window, region, flags) == (WINDOW, 0, 0x12)
        return 0 if self.reject_key else 1

    def CreateSolidBrush(self, color, *_):
        assert color == 0xc600ff
        return 2

    def FillRect(self, dc, rect, brush, *_):
        assert (dc, brush) == (1, 2)
        assert struct.unpack('<4i', self.cpu.mem_read(rect, 16)) == (0, 0, 800, 480)
        self.key_paints += 1
        return 1

    def DeleteObject(self, brush, *_):
        assert brush == 2
        return 1

    def ReleaseDC(self, window, dc, *_):
        assert (window, dc) == (WINDOW, 1)
        return 1

    def lock(self, instance, rect, desc, flags, event, *_):
        assert instance == OVERLAY and not (rect or event) and flags == 2
        if self.busy:
            return STILL_DRAWING
        if self.lose_surface:
            self.lose_surface = False
            return SURFACE_LOST
        if self.revoke_on_lock:
            self.safe_to_present = False
        layout = 14 | (0x80000 if self.short_surface else 0)
        self.cpu.mem_write(desc + 4, struct.pack('<5I', layout, self.height, self.width,
                                                 4 if self.bad_pitch else self.pitch, 0))
        self.put(desc + 32, self.surface)
        if self.short_surface:
            self.put(desc + 104, 19)
        return 0

    def unlock(self, instance, rect, *_):
        assert instance == OVERLAY and not rect
        if self.preempt:
            self.safe_to_present = False
        return FAILED if self.bad_unlock else 0

    def update(self, instance, src, primary, dst, flags, effects, *_):
        assert instance == OVERLAY and primary == PRIMARY and not effects
        if flags == 0x20:
            assert not (src or dst)
            self.lifecycle.append('hide')
            return 0
        assert flags == 0x400
        assert struct.unpack('<4i', self.cpu.mem_read(src, 16)) == (0, 0, self.width, self.height)
        assert struct.unpack('<4i', self.cpu.mem_read(dst, 16)) == (0, 0, 800, 480)
        return FAILED if self.reject_show else 0

    def safe(self, *_):
        return int(self.safe_to_present)

    def memset(self, address, byte, size, *_):
        self.cpu.mem_write(address, bytes([byte]) * size)
        return address

    def divide(self, divisor, dividend, *_):
        quotient, remainder = divmod(dividend, divisor)
        self.cpu.reg_write(UC_ARM_REG_R1, remainder)
        return quotient

    def wsprintfW(self, *_):
        return 0

    def OutputDebugStringW(self, *_):
        return 0


BACK = RAM + 0x500
DESC = RAM + 0x800
CHAIN39 = '6426e5f4be92c1fce20b900cb199ba52236a12acd0b80b80e57c8becbcdfb7c9'


class Chain(DirectDraw):
    teardown = ['hide', BACK, OVERLAY, PRIMARY, DRAW]
    span = 96
    mode = ''
    index = 0

    def __init__(self, path):
        super().__init__(path)
        self.com(OVERLAY, {5: 'attached', 7: 'flip'})
        self.com(BACK, {2: 'release', 19: 'lock', 26: 'unlock'})
        self.history = []
        self.cpu.mem_write(SURFACE, b'\xa5' * self.span)

    def create_surface(self, draw, desc, out, outer, *_):
        caps = self.word(desc + 100)
        if caps == 0x40:
            return super().create_surface(draw, desc, out, outer)
        assert draw == DRAW and PRIMARY in self.objects and OVERLAY not in self.objects and not outer
        assert caps == 0x14 and self.word(desc+4) == 0x1027 and self.word(desc+24) == 2
        assert self.cpu.mem_read(desc+76,4) == b'UYVY'
        if self.reject_overlay:
            return FAILED
        self.objects.add(OVERLAY)
        self.put(out, OVERLAY)
        return 0

    def attached(self, instance, user, callback, *_):
        assert instance == OVERLAY and not user and BACK not in self.objects
        if self.mode == 'absent':
            return 0
        self.objects.add(BACK)
        self.put(DESC, 108)
        self.put(DESC+100, 8 if self.mode == 'front' else 2)
        # Tail-call the actual compiled enumeration callback. CANCEL=DD_OK=0.
        self.cpu.reg_write(UC_ARM_REG_R0, BACK)
        self.cpu.reg_write(UC_ARM_REG_R1, DESC)
        self.cpu.reg_write(UC_ARM_REG_R2, user)
        self.cpu.reg_write(UC_ARM_REG_PC, callback)

    def lock(self, instance, *args):
        assert instance == BACK and BACK in self.objects
        self.surface = SURFACE + 32 * ((self.index+1) % 3)
        self.history.append(self.surface)
        return super().lock(OVERLAY, *args)

    def unlock(self, instance, rect, *_):
        assert instance == BACK
        return super().unlock(OVERLAY, rect)

    def flip(self, instance, override, flags, *_):
        assert instance == OVERLAY and not (override or flags)
        assert self.calls['unlock'] == self.calls['flip']
        if self.mode == 'busy':
            return STILL_DRAWING
        if self.mode == 'lose':
            self.safe_to_present = False
        self.index += 1
        return 0


class KeyRevocation(DirectDraw):
    """Revoke after SHOW but before the first destination key is painted."""
    stage = None

    def GetDCEx(self, *args):
        dc = super().GetDCEx(*args)
        if self.stage == 'dc':
            self.safe_to_present = False
        return dc

    def CreateSolidBrush(self, *args):
        brush = super().CreateSolidBrush(*args)
        if self.stage == 'brush':
            self.safe_to_present = False
        return brush


class ChainRevocation(KeyRevocation, Chain):
    pass


def check_key_acquisition(path, stage, factory=KeyRevocation):
    a = factory(path)
    a.stage = stage
    assert a.present_status() == 0
    assert a.calls['ReleaseDC'] == 1 and a.calls['DeleteObject'] == 1
    assert not a.objects and a.lifecycle == a.teardown
    paints = a.key_paints
    a.stage = None
    a.safe_to_present = True
    assert a.present_status() == 1 and a.key_paints == paints + 1
    a.yield_output()
    assert not a.objects
    return paints


def require_revocation(provider, rom):
    """Run ownership checks on exactly the in-memory bytes about to be staged."""
    if not __debug__:
        raise ValueError('DirectDraw qualification requires Python assertions')
    class Snapshot:
        rom_evidence = rom

        def read_bytes(self):
            return provider

    try:
        snapshot = Snapshot()
        if 'I30DdrawPresentStatus' not in DirectDraw(snapshot).exports:
            raise ValueError('Provider lacks status and ownership retry support')
        chain = sha256(provider).hexdigest() == CHAIN39
        verify(snapshot, Chain if chain else DirectDraw)
        for stage in ('dc', 'brush'):
            if check_key_acquisition(snapshot, stage, ChainRevocation if chain else KeyRevocation):
                raise ValueError('Key painted after display revocation during ' + stage)
    except AssertionError as exc:
        raise ValueError('DirectDraw lifecycle or camera revocation check failed') from exc


def verify(path, factory=DirectDraw):
    expected = b'\x10\x00\x20\x01\x11\x02\x21\x03' + b'\xa5' * 4
    expected += b'\x10\x04\x20\x05\x11\x06\x21\x07' + b'\xa5' * 4
    normal = factory(path)
    assert normal.present() == 1
    assert normal.cpu.mem_read(normal.surface, len(expected)) == expected
    assert normal.present() == 1 and normal.calls['create_draw'] == 1
    if normal.calls['GetDCEx']:
        assert normal.key_paints == 1 and normal.calls['ReleaseDC'] == 1
        key_failure = factory(path)
        key_failure.reject_key = True
        assert key_failure.present() == 0 and not key_failure.objects
        assert key_failure.lifecycle == factory.teardown
        assert key_failure.key_paints == 0
    normal.yield_output()
    assert normal.lifecycle == factory.teardown
    lost = factory(path)
    lost.lose_surface = True
    assert lost.present() == 1 and lost.calls['create_draw'] == 2
    lost.yield_output()
    for fault in ('bad_pitch', 'short_surface', 'bad_unlock', 'reject_show', 'preempt'):
        test = factory(path)
        setattr(test, fault, True)
        assert test.present() == 0 and not test.objects, fault
        assert test.calls['unlock'] == 1, fault
        assert test.calls['update'] == (fault == 'reject_show'), fault
        if fault in ('bad_pitch', 'short_surface'):
            assert test.cpu.mem_read(SURFACE, factory.span) == b'\xa5' * factory.span
    partial = factory(path)
    partial.reject_overlay = True
    assert partial.present() == 0 and not partial.objects
    assert partial.lifecycle == [PRIMARY, DRAW]
    denied = factory(path)
    denied.safe_to_present = False
    assert denied.present() == 0 and not denied.calls['create_draw']
    if 'I30DdrawPresentStatus' in normal.exports:
        busy = factory(path)
        assert busy.present_status() == 1
        busy.busy = True
        assert busy.present_status() == 0 and busy.lifecycle == factory.teardown
        assert not busy.objects
        busy.busy = False
        assert busy.present_status() == 1
        busy.yield_output()
        permanent = factory(path)
        permanent.bad_pitch = True
        assert permanent.present_status() == 0xffffffff and not permanent.objects
        for shown in (False, True):
            locked = factory(path)
            if shown:
                assert locked.present_status() == 1
            locked.cpu.mem_write(SURFACE, b'Z' * factory.span)
            locked.revoke_on_lock = True
            assert locked.present_status() == 0
            assert locked.cpu.mem_read(SURFACE, factory.span) == b'Z' * factory.span
            assert locked.calls['unlock'] == 1 + int(shown) and not locked.objects
            assert locked.lifecycle.count('hide') == int(shown)
        preempted = factory(path)
        preempted.preempt = True
        assert preempted.present_status() == 0 and not preempted.calls['update'] and not preempted.objects


def verify_neon(path, build):
    dll = (build / 'i30nav.dll').read_bytes()
    manifest = json.loads((build / 'abi.json').read_bytes())['i30nav.dll']
    assert sha256(dll).hexdigest() == manifest['sha256']
    base = 0x30000000
    image = pefile.PE(data=dll)
    code = image.get_memory_mapped_image(ImageBase=base)
    source, surface = 0x31000000, 0x31100000
    rng = random.Random(64)
    for coded_w, coded_h, left, top, w, h in ((24, 6, 2, 1, 14, 3), (24, 6, 2, 1, 18, 3),
                                            (800, 480, 0, 0, 800, 480)):
        test = DirectDraw(path)
        test.instruction_limit = 10_000_000
        test.timeout_us = 10_000_000
        test.cpu.mem_map(base, (len(code) + 4095) & ~4095)
        test.cpu.mem_write(base, code)
        test.cpu.reg_write(UC_ARM_REG_C1_C0_2, 0x00f00000)
        test.cpu.reg_write(UC_ARM_REG_FPEXC, 1 << 30)
        test.cpu.mem_map(source, 2 * 1024 * 1024)
        test.width, test.height, test.pitch = w, h, w * 2 + 7
        test.surface = surface
        pixels = coded_w * coded_h
        image420 = rng.randbytes(pixels * 3 // 2)
        test.cpu.mem_write(source, image420)
        test.cpu.mem_write(GEOMETRY, struct.pack('<6I', coded_w, coded_h, left, top, w, h))
        total = test.pitch * h
        test.cpu.mem_write(surface, b'\xa5' * (total + 16))
        result = test.run(test.exports['I30DdrawPresentWithPacker'],
                          (WINDOW, GEOMETRY, source, test.safety, 0, base + manifest['neon_uyvy_rva']))
        assert result == 1
        expected = bytearray()
        for row in range(top, top + h):
            y = row * coded_w + left
            c = (row // 2) * (coded_w // 2) + left // 2
            for i in range(w // 2):
                expected.extend((image420[pixels + c + i], image420[y + i * 2],
                                 image420[pixels * 5 // 4 + c + i], image420[y + i * 2 + 1]))
            expected.extend(b'\xa5' * 7)
        assert test.cpu.mem_read(surface, total + 16) == expected + b'\xa5' * 16
        assert test.cpu.mem_read(source, len(image420)) == image420
        test.yield_output()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('provider', type=Path)
    parser.add_argument('--staging-compiler', type=Path, help='Also exercise the ARM WM_COPYDATA sender')
    parser.add_argument('--neon-build', type=Path, help='Call the linked navigation packer through the SDK provider')
    parser.add_argument('--rom-exports', type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Assertions required')
    if args.rom_exports:
        import emulate_ce_usb
        emulate_ce_usb.FORMAT = args.rom_exports.resolve(strict=True)
    verify(args.provider)
    print('CE ARM provider: 9 DirectDraw lifecycle scenarios passed')
    if 'I30DdrawPresentStatus' in DirectDraw(args.provider).exports:
        print('CE ARM provider status: busy/reopen, permanent rejection and mid-frame preemption passed')
    if args.neon_build:
        verify_neon(args.provider, args.neon_build)
        print('CE ARM/NEON provider callback: cropped, scalar-tail and WVGA output passed')
    if args.staging_compiler:
        from verify_gd13my_accel import AccelProbe, EXIT_API, ROOT, build, rom_exports

        with TemporaryDirectory(dir=ROOT / 'build') as folder:
            work = Path(folder)
            target, _ = build(args.staging_compiler.resolve(strict=True), work, work,
                              rom_exports(args.rom_exports) if args.rom_exports else rom_exports(),
                              'i30-ddraw-staging', EXIT_API, (ROOT / 'tests/test_ce_ddraw_staging.c',),
                              flags=('-Werror', '-fno-zero-initialized-in-bss'))
            AccelProbe(target).verify()
        print('CE ARM sender: I420 and UYVY staging, allocation failure, growth and fallback passed')
