"""Compare host wakeup with the chosen PYTHONPATH (0668808 or A005).
Run each tree twice in ABBA order. No audio hardware is opened.
"""
import json
import statistics
import threading
import time

from gd13my_guest_audio import GuestAudioOutput, GuestAudioSettings
from i30_receiver.audio import MUSIC


def measure():
    block = bytes([1, 0]) * 1920
    times = []
    done = threading.Event()

    class Output:
        def ready(self):
            return True

        def start(self):
            pass

        def close(self):
            pass

        def write(self, pcm):
            assert pcm == block
            times.append((time.perf_counter_ns() - start) / 1e6)
            done.set()

    sink = GuestAudioOutput(Output(), GuestAudioSettings(volume=1.0))
    sink.set_stock_media(False, 35)
    sink.open_stream(0, 0, MUSIC, 16)
    sink.start()
    try:
        for i in range(80):
            time.sleep(.001 * (i % 7 + 1))
            done.clear()
            start = time.perf_counter_ns()
            sink.push(0, block)
            if not done.wait(2):
                raise RuntimeError("host output did not consume block")
    finally:
        sink.close()
    assert len(times) == 80
    return dict(n=len(times), median_ms=statistics.median(times), p95_ms=sorted(times)[75])


if __name__ == '__main__':
    if not __debug__:
        raise ValueError("enable assertions")
    print(json.dumps(measure()))
