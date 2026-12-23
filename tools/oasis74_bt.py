"""Read-only paired Samsung and Audiosrv overlap probe. Never starts playback."""
import argparse
import json
from pathlib import Path
import time
import sys

from oasis62_audio import collect, snapshot


def visible(path):
    count = 0
    dsp = False
    with path.open('rb') as stream:
        while line := stream.readline(65537):
            if len(line) > 65536:
                raise ValueError('long record')
            if not line.endswith(b'\n'):
                break
            r = json.loads(line)
            if r['event'] == 'start58':
                dsp = r['decoder'] == 'dsp'
            elif dsp and r['event'] == 'ack' and r['lcd']['visible']:
                count += 1
    return count


def probe(path, seconds):
    import psutil
    from pycaw.pycaw import AudioUtilities
    from pycaw.api.endpointvolume import IAudioMeterInformation

    pre = collect(path)
    pid = psutil.win_service_get('Audiosrv').pid()
    if not pid:
        raise ValueError('no Audiosrv')
    start = time.monotonic()
    prior = visible(path)
    samples = []
    print("meter ready", file=sys.stderr, flush=True)
    while time.monotonic() - start < seconds:
        sessions = [s for s in AudioUtilities.GetAllSessions() if s.ProcessId == pid]
        meters = [s._ctl.QueryInterface(IAudioMeterInformation) for s in sessions]
        peaks = []
        for _ in range(10):
            peaks.append(max((m.GetPeakValue() for m in meters), default=0))
            time.sleep(0.08)
        cursor = visible(path)
        samples.append(dict(s=round(time.monotonic()-start, 3), streams=len(meters),
                            peak=round(max(peaks), 6), nonzero=sum(v>0 for v in peaks),
                            visible=cursor-prior, event=snapshot(path)['event_s']))
        prior = cursor
    post = collect(path)
    return dict(pre=pre, samples=samples, post=post)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('trial', type=Path)
    p.add_argument('--seconds', type=int, choices=range(5, 61), default=15)
    args = p.parse_args()
    print(json.dumps(probe(args.trial, args.seconds)))
