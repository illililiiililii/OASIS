"""OASIS PC only. Record completed MMC requests in order, including overwrites."""
from pathlib import Path
import runpy
import sys
from struct import Struct

HEADER = Struct('<III')


def capture(stream):
    from gd13my_mmio import ReadOnlyHsMmc
    original = ReadOnlyHsMmc.write_data
    seq = 0

    def write(card, data):
        nonlocal seq
        lba = card.write_lba
        payload = card.write_payload
        original(card, data)
        if lba is None or card.write_lba is not None:
            return
        if not payload or len(payload) % 512 or len(payload)>32*1024*1024:
            raise ValueError('Unexpected MMC request')
        seq += 1
        stream.write(HEADER.pack(seq, lba, len(payload)//512))
        stream.write(payload)

    ReadOnlyHsMmc.write_data = write


if __name__ == '__main__':
    if '--volatile-writes' not in sys.argv or '--staged-usb-32k' not in sys.argv:
        raise ValueError('Disposable staged bench only')
    trace = Path(sys.argv[sys.argv.index('--frame')+1]).with_suffix('.mmc')
    with trace.open('xb') as out:
        capture(out)
        runpy.run_path(str(Path(__file__).with_name('av9_observe.py')),run_name='__main__')
