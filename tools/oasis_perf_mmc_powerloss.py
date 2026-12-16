"""Offline synthetic MMC fault experiment against an exact local Git revision."""
import argparse
import hashlib
import json
import subprocess
import tempfile
import types


def load(revision):
    raw = subprocess.check_output(['git', 'show', f'{revision}:tools/gd13my_mmio.py'])
    mod = types.ModuleType('mmio_revision')
    exec(compile(raw, f'{revision}:tools/gd13my_mmio.py', 'exec'), mod.__dict__)
    return mod.ReadOnlyHsMmc, hashlib.sha256(raw).hexdigest()


def setup(cls, f):
    card = cls(f, writable_lbas=(0, 4))
    card.state = 4
    card.write(0x134, 4, card.TC | card.BWR | card.DTO | card.ERRI)
    card.write(0x138, 4, card.TC | card.BWR | card.DTO | card.ERRI)
    card.write(0x104, 4, (2 << 16) | 512)
    card.write(0x108, 4, 1)
    card.write(0x10c, 4, (25 << 24) | (1 << 21))
    card.write(0x130, 4, 0xffffffff)
    return card


def state(card):
    return {'status': card.read(0x130, 4), 'irq': card.irq_pending(),
            'overlay_lbas': sorted(card.overlay), 'position': card.position,
            'pending_lba': card.write_lba, 'outcomes': dict(card.write_outcomes)}


def words(card, n, value):
    for _ in range(n):
        card.write(0x120, 4, value)


class FailSecond(dict):
    def __setitem__(self, key, value):
        if key == 2:
            raise OSError('injected overlay failure')
        super().__setitem__(key, value)


class FaultImage:
    def __init__(self, image, short):
        self.image, self.short = image, short

    def fileno(self):
        return self.image.fileno()

    def seek(self, *args):
        return self.image.seek(*args)

    def read(self, _):
        if self.short:
            return b'\xa5' * 12
        raise OSError('injected backing read failure')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--revision', default='187d106')
    args = parser.parse_args()
    cls, digest = load(args.revision)
    with tempfile.TemporaryFile() as f:
        f.write(b'\xa5' * 2048)
        f.flush()
        c = setup(cls, f)
        words(c, 128, 0x11111111)
        first = state(c)
        c.write(0x130, 4, c.BWR)
        words(c, 128, 0x22222222)
        done = state(c)
        assert first['overlay_lbas'] == [] and first['status'] & c.BWR and first['irq']
        assert done['overlay_lbas'] == [1, 2] and done['status'] & c.TC and done['irq']
        f.seek(0)
        assert f.read() == b'\xa5' * 2048
        restart = cls(f, writable_lbas=(0, 4))
        assert restart.overlay == {}
        d = setup(cls, f)
        words(d, 128, 0x11111111)
        d.command(12, 0, 0)
        stop = state(d)
        assert stop['overlay_lbas'] == [] and stop['pending_lba'] is None
        e = setup(cls, f)
        e.overlay = FailSecond()
        error = None
        try:
            words(e, 256, 0x33333333)
        except OSError as exc:
            error = str(exc)
        failed = state(e)
        assert error and failed['overlay_lbas'] == [1] and not failed['status'] & e.TC
        read_cases = {}
        for short in (True, False):
            r = cls(FaultImage(f, short), writable_lbas=(0, 4))
            r.state = 4
            r.write(0x104, 4, 512)
            r.write(0x108, 4, 0)
            err = None
            try:
                r.write(0x10c, 4, (17 << 24) | (1 << 21))
            except OSError as exc:
                err = str(exc)
            read_cases['short' if short else 'exception'] = {'status': r.read(0x130, 4), 'error': err}
        assert read_cases['short']['status'] & cls.DTO and read_cases['short']['status'] & cls.ERRI
        assert read_cases['exception']['error'] and not read_cases['exception']['status'] & cls.ERRI
        print(json.dumps({'revision': args.revision, 'source_sha256': digest,
                          'scope': 'synthetic volatile overlay and temporary file; no physical MMC',
                          'after_one_sector': first, 'after_two_sectors': done,
                          'new_instance_overlay': sorted(restart.overlay),
                          'backing_unchanged': True, 'cmd12_after_one_sector': stop,
                          'injected_error': error, 'injected_error_state': failed,
                          'backing_read_faults': read_cases}, indent=2))


if __name__ == '__main__':
    main()
