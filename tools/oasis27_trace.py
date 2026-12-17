"""OASIS PC only. Record completed MMC requests in order, including overwrites."""
from pathlib import Path
import runpy
import sys
from struct import Struct

HEADER = Struct('<III')


def capture(stream, *, checkpoint=None):
    from gd13my_mmio import ReadOnlyHsMmc
    original = ReadOnlyHsMmc.write_data
    from oasis29_interlock import Interlock
    seq = 0
    guard = None

    def write(card, data):
        nonlocal seq, guard
        lba = card.write_lba
        payload = card.write_payload
        end = card.position + len(data)
        if (lba is None or not data or end > len(payload) or len(payload) % 512
                or len(payload)>32*1024*1024):
            raise ValueError('Unexpected MMC request')
        if guard is None:
            guard = Interlock(card)
        if guard.failed or guard.card is not card:
            raise ValueError('Invalid MMC trace state')
        if end < len(payload):
            original(card, data)
            return
        # The virtual controller publishes every sector on the last FIFO write.
        # Inspect that final span too, before invoking the controller.
        payload[card.position:end] = data
        # Bind the admission and optional checkpoint to the same immutable
        # bytes the controller will publish. A checkpoint callback may fail
        # or mutate its caller's state; never publish an unconfirmed request.
        prepared = bytes(payload)
        position = card.position
        guard.prepare(card, lba, prepared)
        if checkpoint is not None:
            # Optional offline experiment. Never grant write authority here.
            from oasis29_interlock import START
            checkpoint.confirm(lba - START, prepared)
        if (card.write_lba != lba or card.position != position or
                card.write_payload is not payload or payload != prepared):
            raise ValueError('MMC request changed after pre-publication checks')
        original(card, data)
        if card.write_lba is not None:
            raise ValueError('Missing completion')
        seq += 1
        header = HEADER.pack(seq, lba, len(payload)//512)
        if stream.write(header)!=len(header) or stream.write(payload)!=len(payload):
            raise OSError('Incomplete MMC observation')
        guard.complete()

    ReadOnlyHsMmc.write_data = write


if __name__ == '__main__':
    if '--volatile-writes' not in sys.argv or '--staged-usb-32k' not in sys.argv:
        raise ValueError('Disposable staged bench only')
    trace = Path(sys.argv[sys.argv.index('--frame')+1]).with_suffix('.mmc')
    with trace.open('xb') as out:
        capture(out)
        runpy.run_path(str(Path(__file__).with_name('av9_observe.py')),run_name='__main__')
