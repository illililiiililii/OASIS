"""Alternating native microbench; does not measure WinCE boot or display."""
import argparse
import ctypes
import json
from pathlib import Path
import time

from gd13my_block_clock import GpTimerRead


def run(path, count=30_000_000, repeats=5):
    library = ctypes.CDLL(str(path.resolve()))
    bench = library.oasis_timer_bench
    bench.argtypes = (ctypes.POINTER(GpTimerRead), ctypes.c_uint64, ctypes.c_int)
    bench.restype = ctypes.c_uint64
    data = (ctypes.c_uint8 * 4096)()
    data[0x28:0x2c] = (0x78, 0x56, 0x34, 0x12)
    units = ctypes.c_uint64(123456789)
    timer = GpTimerRead.__new__(GpTimerRead)
    ctypes.Structure.__init__(timer, ctypes.cast(data, ctypes.c_void_p),
                              ctypes.cast(ctypes.pointer(units), ctypes.c_void_p),
                              300, 4500000, 0, 32768, 1)
    samples = []
    for repetition in range(repeats):
        for candidate in ((0, 1) if repetition % 2 == 0 else (1, 0)):
            wall, cpu = time.perf_counter(), time.process_time()
            checksum = bench(ctypes.byref(timer), count, candidate)
            samples.append({'repetition': repetition, 'candidate': bool(candidate),
                            'wall_s': time.perf_counter() - wall,
                            'cpu_s': time.process_time() - cpu, 'checksum': checksum})
    if len({item['checksum'] for item in samples}) != 1:
        raise ValueError('Timer benchmark checksums differ')
    return {'scope': 'native arithmetic loop, no Unicorn or guest', 'count_per_sample': count,
            'repeats': repeats, 'samples': samples}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('library', type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.library), indent=2))
