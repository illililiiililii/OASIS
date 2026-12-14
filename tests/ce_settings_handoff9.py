"""Exercise CE settings PE handoff without real system, registry or USB access."""
from pathlib import Path
import argparse
from hashlib import sha256
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import emulate_ce_usb as ce

SAFE = r'\DiskA\i30-aa-safe.opt'
PENDING = r'\DiskA\i30-aa-usb-pending.opt'


class Revoked(ce.Settings):
    def __init__(self, path, fault):
        self.fault = fault
        self.injected = False
        super().__init__(path, 'usb-auto')

    def CreateFileW(self, name, *args):
        if self.text(name)==PENDING and self.fault=='competing':
            self.injected = True
            self.files.add(PENDING)
        return super().CreateFileW(name, *args)

    def DeleteFileW(self, name, *_):
        if self.text(name)==PENDING and self.fault=='stale':
            self.injected = True
            self.attribute_error = 5
            return 0
        return super().DeleteFileW(name)

    def GetFileAttributesW(self, name, *_):
        if self.text(name)==SAFE and self.fault in ('denied','directory'):
            self.injected = True
            self.attribute_error = 5
            return 0x10 if self.fault=='directory' else 0xffffffff
        return super().GetFileAttributesW(name)

    def EventModify(self, gate, operation, *_):
        result = super().EventModify(gate, operation)
        if operation == 3 and self.fault == 'stop':
            self.injected = True
            return 0
        return result

    def CloseHandle(self, handle, *_):
        if (self.fault == 'close' and handle == 4) or (self.fault == 'publish' and handle == 200):
            self.injected = True
            return 0
        return 1

    def RegDeleteKeyW(self, parent, key, *_):
        if self.fault == 'safe':
            self.injected = True
            self.files.add(SAFE)
        return super().RegDeleteKeyW(parent, key)


def verify(path):
    executable = path.read_bytes()
    assert b'I30UTC01' not in executable and '-i30clock'.encode('utf-16le') not in executable
    for fault in ('stop','close','safe'):
        window = Revoked(path, fault)
        result = window.start()
        assert window.injected and not window.wake_posts and PENDING not in result['files']
        assert not result['result'].startswith('Phone answered')
    window = Revoked(path, 'competing')
    window.start()
    assert window.injected and not window.wake_posts and PENDING in window.files
    window = Revoked(path, 'publish')
    window.start()
    assert window.injected and not window.wake_posts and PENDING not in window.files
    for fault in ('stale','denied','directory'):
        window = Revoked(path, fault)
        if fault=='stale':
            window.files.add(PENDING)
        window.start()
        assert window.injected and not window.wake_posts and not window.registrations, fault
    for case in ('version-ok','version-failed','timeout','no-accessory-reenumeration',
                 'usb-auto','wake','cancel','missing-driver','already-running',
                 'create-failure','write-failure','existing-key','boot-disabled',
                 'clock-boot','resident','native-usb-auto'):
        window = ce.Settings(path, case)
        result = window.start()
        if case == 'usb-auto':
            assert result['result'].startswith('Phone answered') and result['files']==[PENDING]
        elif case == 'resident':
            assert result['result']=='Android Auto auto-connect stopped.' and result['status_resets']==[4,4]
        elif case == 'native-usb-auto':
            assert window.wake_posts==2 and not window.registrations and not window.files
        elif case in ('boot-disabled','clock-boot','missing-driver','already-running'):
            assert not window.registrations
    ce.Settings(path,'preferences').exercise_preferences()
    print('settings PE',sha256(executable).hexdigest(),'8 revoked + 16 startup cases + preferences')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('exe',type=Path)
    p.add_argument('rom_exports',type=Path)
    if not __debug__:
        p.error('assertions required')
    args = p.parse_args()
    ce.FORMAT = args.rom_exports
    verify(args.exe)
