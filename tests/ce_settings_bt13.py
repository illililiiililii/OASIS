"""Inject CE registry close faults into the exact settings PE in Unicorn only."""
import argparse
from hashlib import sha256
from pathlib import Path

from ce_settings_handoff9 import ce, PENDING


class CloseFailure(ce.Settings):
    def __init__(self, path, index, existing, denied=0, write_failure=False):
        super().__init__(path, 'usb-auto')
        self.index = index
        self.existing = existing
        self.denied = denied
        self.write_failure = write_failure
        self.attempts = []
        self.deleted = []
        self.closes = []
        self.sleeps = []

    def RegCreateKeyExW(self, root, path, reserved, cls, options, access, security, output, disposition):
        key = self.text(path)
        assert key not in self.attempts
        self.attempts.append(key)
        rc = super().RegCreateKeyExW(root, path, reserved, cls, options, access, security, output, disposition)
        if self.keys.index(key) in self.existing:
            assert self.registrations.pop() == key
            self.put(disposition, 2)
        return rc

    def RegSetValueExW(self, handle, *args):
        if handle == 100 + self.index and self.write_failure:
            return 5
        return super().RegSetValueExW(handle, *args)

    def RegCloseKey(self, handle, *_):
        key = self.handles[handle]
        assert key not in self.closes
        self.closes.append(key)
        super().RegCloseKey(handle)
        # Return an error even when the OS discarded its handle. A second
        # close would be invalid. Model a retained key separately on delete.
        return 5 if handle == 100 + self.index else 0

    def RegDeleteKeyW(self, root, path, *_):
        key = self.text(path)
        assert key in self.registrations and self.disabled
        self.deleted.append(key)
        if key == self.keys[self.index] and self.deleted.count(key) <= self.denied:
            return 5
        return super().RegDeleteKeyW(root, path)

    def Sleep(self, ms, *_):
        if ms == 500:
            return super().Sleep(ms)
        assert ms == 50
        self.sleeps.append(ms)
        return 0

    def check(self, before):
        assert not self.run(self.pe.OPTIONAL_HEADER.AddressOfEntryPoint)
        expected = self.keys[:6 if before else self.index + 1]
        assert self.closes == self.attempts == expected
        kept = {k for i,k in enumerate(expected) if i in self.existing}
        removed = [k for k in reversed(expected) if k not in kept]
        if self.denied:
            assert self.deleted == [self.keys[self.index]] * min(3, self.denied) + removed
            if self.denied >= 4:
                kept.add(removed.pop(0))
        else:
            assert self.deleted == removed
        assert set(self.values) == kept and self.removed == removed
        assert len(self.sleeps) == min(self.denied, 3)
        assert self.calls['WaitForMultipleObjects'] == int(before)
        assert self.disabled and self.wake_posts == (2 if before else 0)
        assert (PENDING in self.files) == before
        assert self.messages[-1].startswith('Phone answered') == before


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('exe', type=Path)
    p.add_argument('rom_exports', type=Path)
    p.add_argument('--before', action='store_true', help='Confirm old false handoff on the original PE')
    args = p.parse_args()
    if not __debug__:
        p.error('Enable assertions')
    ce.FORMAT = args.rom_exports
    sha = sha256(args.exe.read_bytes()).hexdigest()
    if args.before:
        assert sha == 'dc5a2e2c102d86f2925d06537d79b659c07e9de21aa918d19b1242d746d3499c'
    total = 0
    for index in range(6):
        for existing in ((), (index,), (0, 2, 5)):
            CloseFailure(args.exe, index, existing).check(args.before)
            total += 1
    if not args.before:
        for denied in (1, 3, 4):
            CloseFailure(args.exe, 4, (0, 2), denied).check(False)
            total += 1
        for existing in ((), (2, 4)):
            CloseFailure(args.exe, 4, existing, write_failure=True).check(False)
            total += 1
        assert ce.Settings(args.exe, 'usb-auto').start()['files'] == [PENDING]
    print(sha, total, 'false handoffs reproduced' if args.before else 'faults blocked, normal handoff preserved')
