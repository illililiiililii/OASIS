"""Replay the same three RAM planes and one-byte mutations against all PC readers."""
import json
from hashlib import sha256
from statistics import median
from time import perf_counter_ns
from random import Random
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from check89_rgb import LcdDisplay, plane, video, Native89
from oasis_perf_snapshot import SnapshotReader


def measure():
    if not __debug__:
        raise ValueError('require all checks')
    from gd13my_display import scanout_png
    from PIL import Image
    from io import BytesIO
    rng = Random(900)
    bases = (0x200000, 0x400000, 0x600000)
    mem = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    mem.mem_map(bases[0], 0x600000)
    mem.mem_write(bases[0], b'\x18\xf8'*384000)
    for base in bases[1:]:
        mem.mem_write(base, rng.randbytes(768000))
    def valid(address, size):
        return address in bases and size == 768000
    native = Native89()
    trials = {}
    for slots in (0, 2, 5):
        d = LcdDisplay()
        d.active = plane(bases[0], 800, 480)
        d.video = plane(bases[1], 800, 480)
        d.uyvy = (video(bases[2], 0, 0, 800, 480, 800, 480),)
        d.color_key = 0xf818
        if slots:
            d._native89 = native
            d._snapshot_reader = SnapshotReader(mem, max_entries=slots)
        trials[slots] = d
    costs = {k: [[], []] for k in trials}
    dig = sha256()
    png, decode, direct = [], [], []
    for n in range(144):
        change = n % 4 == 0
        if change:
            # Alternate foreground, backdrop, first and last UYVY bytes.
            base = bases[n//4 % 3]
            mem.mem_write(base + (767999 if (n//4) % 2 else 0), bytes([n+1]))
        results = []
        for k in ((0, 2, 5) if n % 3 == 0 else (2, 5, 0) if n % 3 == 1 else (5, 0, 2)):
            d = trials[k]
            t = perf_counter_ns()
            result = d.capture_rgb(mem.mem_read, valid)
            cost = perf_counter_ns()-t
            if n >= 12:
                costs[k][int(change)].append(cost)
            results.append(result)
        assert results[0] == results[1] == results[2] and results[0][1]
        frame = results[0][1]
        dig.update(frame)
        if change:
            t = perf_counter_ns()
            old = Image.open(BytesIO(frame)).convert('RGB')
            decode.append(perf_counter_ns()-t)
            t = perf_counter_ns()
            new = Image.frombytes('RGB', (800, 480), memoryview(frame)[15:])
            direct.append(perf_counter_ns()-t)
            assert new.tobytes() == old.tobytes()
            t = perf_counter_ns()
            encoded = scanout_png(800, 480, frame)
            png.append(perf_counter_ns()-t)
            assert Image.open(BytesIO(encoded)).convert('RGB').tobytes() == new.tobytes()
    def ms(seq):
        return round(median(seq)/1e6, 4)
    return dict(reference='Python read and composition', planes=3, frames=144, writes=36,
                sha256=dig.hexdigest(), synthetic=True, median_ms={
                    k:dict(static=ms(rows[0]),write=ms(rows[1])) for k,rows in costs.items()},
                hits={k:trials[k]._snapshot_reader.hits for k in (2,5)},
                misses={k:trials[k]._snapshot_reader.misses for k in (2,5)},
                png_ms=ms(png), PIL_decode_ms=ms(decode), PIL_direct_ms=ms(direct))


if __name__ == '__main__':
    print(json.dumps(measure(), indent=2))
