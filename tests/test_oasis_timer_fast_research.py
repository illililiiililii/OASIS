"""Arithmetic equivalence for an opt-in PC timer DLL; never tests hardware."""
import ctypes
from pathlib import Path
import random
import unittest

from gd13my_block_clock import GpTimerRead

DLL = Path(__file__).resolve().parents[1] / 'build/oasis-research/oasis-timer-fast.dll'


@unittest.skipUnless(DLL.is_file(), 'Requires separately built research-only timer DLL')
class TimerFastResearch(unittest.TestCase):
    def test_common_and_fallback_reads_match_original(self):
        library = ctypes.CDLL(str(DLL))
        for name in ('gd13my_gptimer_read', 'gd13my_gptimer_read_original'):
            fn = getattr(library, name)
            fn.argtypes = (ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint, ctypes.c_void_p)
            fn.restype = ctypes.c_uint64
        data = (ctypes.c_uint8 * 4096)()
        units = ctypes.c_uint64()
        timer = GpTimerRead.__new__(GpTimerRead)
        ctypes.Structure.__init__(timer, ctypes.cast(data, ctypes.c_void_p),
                                  ctypes.cast(ctypes.pointer(units), ctypes.c_void_p), 0, 0, 0, 0, 0)
        rng = random.Random(0x0a515)
        for iteration in range(20000):
            units.value = rng.getrandbits(64)
            timer.epoch = rng.getrandbits(64)
            timer.units_per_second = 4500000 if iteration % 5 else rng.choice((0, 1, 10, 1234567))
            timer.ticks_per_second = 32768 if iteration % 7 else rng.choice((0, 100, 1000))
            timer.running = iteration % 11 != 0
            for i in range(0x28, 0x2c):
                data[i] = rng.randrange(256)
            offset = 0x28 if iteration % 3 else rng.choice((0x24, 0x28, 0x38, 0xffc, 0x1000))
            size = 4 if iteration % 4 else rng.choice((0, 1, 2, 3, 4, 5))
            timer.reads = 0
            old = library.gd13my_gptimer_read_original(None, offset, size, ctypes.byref(timer))
            old_reads = timer.reads
            timer.reads = 0
            new = library.gd13my_gptimer_read(None, offset, size, ctypes.byref(timer))
            self.assertEqual((new, timer.reads), (old, old_reads), f'iteration={iteration}')
