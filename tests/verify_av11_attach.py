"""Exercise both callback orders on the same AOA+ADB pair. No real USB."""
import os
from pathlib import Path
import sys
import emulate_ce_usb as ce


class Client(ce.UsbClient):
    def GetFileAttributesW(self, path, *args):
        if self.text(path).endswith('i30-aa-diagnostics.opt'):
            return 0x80
        return super().GetFileAttributesW(path, *args)

    def CreateFileW(self, path, *args):
        if self.text(path) == r'\DiskA3\i30-aa-diagnostics.log':
            return 12345
        return super().CreateFileW(path, *args)

    def GetIdleTime(self, *_):
        return 0

    def SetFilePointer(self, *_):
        return len(self.log)

    def WriteFile(self, handle, data, size, written, *_):
        assert handle == 12345
        self.log.extend(self.cpu.mem_read(data, size))
        self.put(written, size)
        return 1


def verify(path, single):
    ce.FORMAT = Path(os.environ['GD13MY_HOME_EXPORTS'])
    for adb_number in (0, 1):
        for order in ((0, 1), (1, 0)):
            guest = Client(path, 'adb-first')
            guest.log = bytearray()
            for i, number in enumerate((adb_number, 1-adb_number)):
                guest.cpu.mem_write(guest.interfaces + i*0x1c + 6, bytes([number]))
            for i in order:
                guest.attach_interface = guest.interfaces + i*0x1c
                guest.version_header_sent = guest.version_body_sent = False
                assert guest.attach()['accepted'] == (not single or i == 1)
            events = [tuple(map(int, line.split()[2:])) for line in guest.log.splitlines()
                      if b' usb_accessory_open ' in line]
            assert events == [(adb_number ^ i, 1-adb_number) for i in order if not single or i == 1], events
            assert len(guest.wire_writes) == (1 if single else 2)
            assert len(set(guest.wire_writes)) == 1
            print('callback, data', events, 'version writes', len(guest.wire_writes))


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    baseline, experiment = map(Path, sys.argv[1:])
    verify(baseline, False)
    verify(experiment, True)
