"""Drive both real ARM settings dialogs against isolated marker and error fixtures."""
import json
import os
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import build_ce_usb
import emulate_ce_usb as emu
from test_ce_audio_preemption import CC

AUDIO, USB, BOOT = emu.Settings.MARKERS
VIEW = emu.RAM + 0x3000


class Dialog(emu.Settings):
    fault = None

    def GetFileAttributesW(self, path, *args):
        if self.text(path) == BOOT:
            if self.fault == 'directory':
                return 0x10
            if self.fault == 'denied':
                self.attribute_error = 5
                return 0xffffffff
        return super().GetFileAttributesW(path, *args)

    def CreateFileW(self, name, flags, *args):
        path = self.text(name)
        if flags == 0x40000000 and path in self.MARKERS:
            assert args[2] == 1
            if self.fault == 'collision':
                self.files.add(path)
                self.marker_contents[path] = b'foreign'
        return super().CreateFileW(name, flags, *args)

    def ReadFile(self, handle, *args):
        if handle == 203 and self.fault == 'read':
            return 0
        return super().ReadFile(handle, *args)

    def CloseHandle(self, handle, *args):
        if handle == 203 and self.fault == 'close':
            return 0
        return super().CloseHandle(handle, *args)

    def FlushFileBuffers(self, handle, *args):
        if handle == 204 and self.fault in ('corrupt', 'changed'):
            self.marker_contents[AUDIO] = b'foreign'
            return int(self.fault == 'changed')
        return super().FlushFileBuffers(handle, *args)

    def open(self, files, fault=None):
        self.view, self.ended = 0, None
        self.positions.clear()
        self.files = set(files)
        self.marker_contents = dict(files)
        self.fault, self.attribute_error, self.flush_fault = fault, 0, None
        self.cpu.mem_write(VIEW, bytes(36))
        assert self.run(self.dialog, (20, 0x110, 0, VIEW)) == 1
        self.calls.clear()

    def save(self, *ids, ok=False):
        for key in (*ids, 1):
            assert self.ended is None and self.run(self.dialog, (20, 0x111, key, 0)) == 1
        assert self.ended == (1 if ok else None) and self.word(VIEW + 16) == int(not ok)
        assert self.files == set(self.marker_contents)


def check(f, runtime):
    base = emu.Settings(f, 'preferences').exercise_preferences()
    assert base['controls'] == (10 if runtime else 6)
    assert base['independent_auto_flags'] and base['audio_routes'] == 2
    assert b'I30UTC01' not in f.read_bytes()
    automatic = emu.Settings(f, 'usb-auto').start()
    assert automatic['files'] == [r'\DiskA\i30-aa-usb-pending.opt']
    assert automatic['result'].startswith('Phone answered')
    d = Dialog(f, 'preferences')
    d.start()
    for path, control in ((USB, 1003), (BOOT, 1004), (AUDIO, 1005)):
        for content in (b'1\nx', b'\0', b'foreign'):
            d.open({path: content})
            assert d.word(VIEW + {USB: 4, BOOT: 8, AUDIO: 12}[path]) == 1
            d.save(control)
            assert d.marker_contents == {path: content} and not d.calls['DeleteFileW']
        for content in (b'', b'1\n'):
            d.open({path: content})
            valid = not content or path != AUDIO
            d.save(ok=valid)
            assert d.marker_contents == {path: content}
            assert not d.calls['DeleteFileW'] and not d.calls['FlushFileBuffers']
            d.open({path: content})
            d.save(control, ok=valid)
            assert d.marker_contents == ({} if valid else {path: content})
    for fault in ('read', 'close', 'directory', 'denied'):
        d.open({BOOT: b''})
        d.fault = fault
        d.save(1006, 1003, 1004)
        assert d.marker_contents == {BOOT: b''} and not d.calls['FlushFileBuffers']
    d.open({USB: b''})
    d.marker_contents[USB] = b'1\n'
    d.save(1006, 1003)
    assert d.marker_contents == {USB: b'1\n'} and not d.calls['FlushFileBuffers']
    for fault in ('corrupt', 'changed', 'collision'):
        d.open({}, fault)
        d.save(1006, 1003, 1004)
        assert d.marker_contents == {AUDIO: b'foreign'} and not d.calls['DeleteFileW']
    for key in (1003, 1004, 1006):
        d.open({})
        d.flush_fault = 'fail'
        d.save(key)
        assert not d.files and d.calls['DeleteFileW'] == 1
    return dict(bytes=f.stat().st_size, sha256=sha256(f.read_bytes()).hexdigest(),
                controls=base['controls'], routes=base['audio_routes'], pending_handoff=True,
                foreign_preserved=9, legacy_startup=2, blocked_io=4, stale_dialog=True,
                collision_or_replaced=3, failed_flush_cleanup=3)


def main():
    if not __debug__:
        raise ValueError('assertions required')
    rom = Path(os.environ['GD13MY_HOME_EXPORTS'])
    results = {}
    with patch.object(emu, 'FORMAT', rom):
        for runtime in (False, True):
            with TemporaryDirectory() as folder:
                out = Path(folder) / 'app'
                build_ce_usb.build(CC, out, runtime_acceleration=runtime, settings_only=True,
                                   device_build=True, rom_evidence=rom)
                results['runtime' if runtime else 'sw'] = check(out/'i30aa.exe', runtime)
    return dict(arm=True, simulated_files=True, physical=False, builds=results)


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
