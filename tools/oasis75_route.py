"""Pair bounded Android state samples with concurrent PC output and visible LCD counts."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import time

from oasis62_audio import connected, snapshot
from oasis74_bt import visible


def levels(peaks):
    # A muted/idle endpoint can return ~1e-9. A tiny positive float is
    # insufficient evidence of signal. Keep the raw peak for later audits.
    import math
    if not peaks or not all(math.isfinite(p) and 0 <= p <= 1 for p in peaks):
        raise ValueError('invalid meter samples')
    return dict(peak=max(peaks), nonzero=sum(v>0 for v in peaks),
                above_90dbfs=sum(v > 10**(-90/20) for v in peaks))


def monitor(path, decoder, seconds):
    import psutil
    from pycaw.pycaw import AudioUtilities
    from pycaw.api.endpointvolume import IAudioMeterInformation

    if not 5 <= seconds <= 60:
        raise ValueError('duration')
    pid = psutil.win_service_get('Audiosrv').pid()
    if not pid:
        raise ValueError('Audiosrv')
    with connected(path) as sample, ThreadPoolExecutor(max_workers=1) as pool:
        count = visible(path, decoder)
        if not count:
            raise ValueError('no verified frames for decoder')
        start = time.monotonic()
        print('meter ready', file=sys.stderr, flush=True)
        while time.monotonic() - start < seconds:
            streams = [s._ctl.QueryInterface(IAudioMeterInformation)
                       for s in AudioUtilities.GetAllSessions() if s.ProcessId == pid]
            job = pool.submit(sample)
            peaks = []
            for _ in range(10):
                peaks.append(max((m.GetPeakValue() for m in streams), default=0))
                time.sleep(.08)
            now = visible(path, decoder)
            end = snapshot(path)['event_s']
            result = job.result()
            print(json.dumps(dict(t=round(time.monotonic()-start, 3), event=end,
                                  streams=len(streams), **levels(peaks), visible=now-count,
                                  **result)), flush=True)
            count = now


if __name__ == '__main__':
    monitor(Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]))
