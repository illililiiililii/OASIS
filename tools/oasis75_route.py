"""Pair bounded Android state samples with concurrent PC output and visible LCD counts."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import time

from oasis62_audio import before_projection, connected, snapshot
from oasis74_bt import visible


def levels(peaks):
    # A muted/idle endpoint can return ~1e-9. A tiny positive float is
    # insufficient evidence of signal. Keep the raw peak for later audits.
    import math
    if not peaks or not all(math.isfinite(p) and 0 <= p <= 1 for p in peaks):
        raise ValueError('invalid meter samples')
    return dict(peak=max(peaks), nonzero=sum(v>0 for v in peaks),
                above_90dbfs=sum(v > 10**(-90/20) for v in peaks))


def evidence(row):
    """Concurrence only. Audiosrv is shared, and a route alone can be silent."""
    state = row['android']
    if state.get('music_route') != ['a2dp']:
        return 'route'
    if not state.get('players') or not state.get('focus'):
        return 'unknown'
    if not state['players']['media'] or not state['focus']['media_focus']:
        return 'inactive'
    if not row['streams'] or row['above_90dbfs'] < 2:
        return 'quiet'
    return 'concurrent'


def monitor(path, decoder, seconds):
    import psutil
    from pycaw.pycaw import AudioUtilities
    from pycaw.api.endpointvolume import IAudioMeterInformation

    if not 5 <= seconds <= 60:
        raise ValueError('duration')
    pid = psutil.win_service_get('Audiosrv').pid()
    if not pid:
        raise ValueError('Audiosrv')
    pre = path is None
    streak = best = 0
    with (before_projection() if pre else connected(path)) as sample, ThreadPoolExecutor(max_workers=1) as pool:
        count = 0 if pre else visible(path, decoder)
        if not pre and not count:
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
            now = 0 if pre else visible(path, decoder)
            end = None if pre else snapshot(path)['event_s']
            row = dict(t=round(time.monotonic()-start,3),event=end,streams=len(streams),
                       **levels(peaks),visible=now-count,**job.result())
            row['evidence'] = evidence(row)
            streak = streak+1 if row['evidence']=='concurrent' else 0
            best = max(streak,best)
            print(json.dumps(row),flush=True)
            count = now
    return best


if __name__ == '__main__':
    if sys.argv[1:2]==['--before']:
        if len(sys.argv)!=3:
            raise SystemExit('usage: --before seconds')
        # Exit 2 skips the music comparison only. No automatic mode switch.
        raise SystemExit(0 if monitor(None,None,int(sys.argv[2]))>=2 else 2)
    monitor(Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]))
