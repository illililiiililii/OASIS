"""PC only. A007 RAM overlay with CE chain, D preference, optionally the pcm48 pair."""
import sys
from hashlib import sha256
from pathlib import Path

import oasis32_guest as guest
from oasis30_package import PROVIDER


class Observe(guest.ReturnRun):
    capture_ddraw = True
    previous = None

    def inspect_projection(self):
        pair = self.stage, self.phone_port.acks
        if pair != self.previous:
            self.previous = pair
            print('stage', self.clock_ticks(), *pair, flush=True)
        super().inspect_projection()
        if (self.output.parent / 'stop').exists():
            self.closing.set()

    def write_mmio(self, cpu, offset, size, value, target):
        if target[0] == 0x48050000 and offset in (0x4bc, 0x4cc, 0x54c, 0x550, 0x55c):
            print('DSS39', self.clock_ticks(), hex(offset), hex(value), flush=True)
        super().write_mmio(cpu, offset, size, value, target)


def main(dll, name, profile='a007'):
    if profile not in ('a007', 'pcm48', 'clean40', 'gap40'):
        raise ValueError(profile)
    if not __debug__ or not name.startswith('virtual-chain39-'):
        raise ValueError('use a new virtual-chain39-* directory')
    before, runner = guest.seed, guest.ReturnRun
    patch = Path(dll).read_bytes()
    if sha256(patch).hexdigest() != '6426e5f4be92c1fce20b900cb199ba52236a12acd0b80b80e57c8becbcdfb7c9':
        raise ValueError('review and pin a new local chain build before use')
    print("RAM ONLY CE provider", sha256(patch).hexdigest(), flush=True)

    def ram(image, *args):
        sectors = before(image, *args)
        image.seek(0)
        parts = guest.lab.disk_partition_ranges(image.read(512))

        def mount(index, writable=False):
            return guest.PyFatBytesIOFS(guest.Partition(image, parts[index]['lba'], sectors, writable))

        target = '/Application/NAVI/i30ddraw.dll'
        pref = '/i30-aa-accel.opt'
        replacements = {}
        if profile != 'a007':
            from oasis40_package import NEW, WORKER, NAV, DRIVER
            from oasis34_package import REAR
            from oasis35_package import PIN
            worker, usb = WORKER, NEW[DRIVER]
            if profile == 'pcm48':
                worker = guest.lab.WORK / 'astra35/pcm48-worker'
                usb = 'f5a3b69d8d1a576873c5bc19c4a2f615bf108cdbd3e9a6d15c085d5b5d02ce82'
            elif profile == 'clean40':
                worker = guest.lab.WORK / 'astra40/clean-worker'
                usb = '403355a466bf83ce38f373fab55505132979a890b970b45bb71aebe4d242b2c6'
            for file, old, new in (('i30nav.dll', REAR[NAV], NEW[NAV]), ('i30usb.dll', PIN, usb)):
                data = (worker/file).read_bytes()
                assert sha256(data).hexdigest() == new
                replacements['/Application/NAVI/'+file] = old, data
        with mount(0, True) as fs:
            for path, (old, data) in replacements.items():
                assert sha256(fs.readbytes(path)).hexdigest() == old
                with fs.openbin(path, 'r+') as out:
                    assert out.write(data) == len(data)
            assert sha256(fs.readbytes(target)).hexdigest() == PROVIDER
            with fs.openbin(target, 'r+') as out:
                original_size = len(out.read())
                assert original_size <= len(patch) <= 8192
                out.seek(0)
                assert out.write(patch) == len(patch)
        with mount(2, True) as fs:
            fs.writebytes(pref, b'D')
        with mount(0) as fs:
            assert fs.readbytes(target) == patch
            for path, (_, data) in replacements.items():
                assert fs.readbytes(path) == data
        with mount(2) as fs:
            assert fs.readbytes(pref) == b'D'
        return sectors

    guest.seed, guest.ReturnRun = ram, Observe
    try:
        guest.run(name, utc=True, active_rear=True, goodbye=True)
    finally:
        guest.seed, guest.ReturnRun = before, runner


if __name__ == '__main__':
    main(*sys.argv[1:])
