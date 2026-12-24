"""Read-only paired Samsung and Audiosrv overlap probe. Never starts playback."""
import argparse
import json
from pathlib import Path
import time
import sys

from oasis62_audio import collect, snapshot


def touch_to_focus(rows):
    """Bound local reply latency and separate input-to-request delays.

    Match the second complete input event in each operator tap. Do not
    infer when a handset made the request or attribute the gap to it.
    """
    prior = []
    pending = None
    groups = []
    reads = video = 0
    last_in = None
    last = -1
    for t, tick, kind, ch, code, value, *_ in rows:
        if t < last:
            raise ValueError('unordered stage clock')
        last = t
        if (kind, ch, code) == (2, 1, 0x8001):
            prior.append(t)
            up = tick
            last_in = None
            max_idle = busy = errors = reads = video = 0
            previous = t
            start = None
        elif prior and ch == 1 and kind in (75, 76, 77):
            if kind == 75:
                if start is not None:
                    raise ValueError('overlapping reads')
                start = t
                max_idle = max(max_idle, t-previous)
            else:
                if start is not None:
                    busy += t-start
                start = None
                previous = t
                if kind == 76:
                    reads += 1
                    last_in = (t, value)
                else:
                    errors += 1
        elif (kind, ch, code) == (1, 3, 0):
            video += 1
        elif (kind, ch, code) == (1, 0, 18):
            if pending is not None:
                raise ValueError('unresolved focus request')
            pending = t
            if len(prior) == 2:
                lo = prior[-1]
                groups.append(dict(input_s=round(lo/1e9, 4), first_ms=round((t-lo)/1e6, 3),
                                   reads=reads, video=video, errors=errors,
                                   guest_ms=round((tick-up)*1000/32768, 3),
                                   in_ms=round(busy/1e6, 3),
                                   max_between_reads_ms=round(max_idle/1e6, 3),
                                   tail_size=last_in[1] if last_in else None,
                                   tail_ms=round((t-last_in[0])/1e6, 3) if last_in else None,
                                   replies=[]))
            elif prior:
                raise ValueError('expected isolated DOWN/UP pair')
            prior.clear()
        elif (kind, ch, code) == (2, 0, 19) and pending is not None:
            if groups:
                groups[-1]['replies'].append((value, round((t-pending)/1e6, 3)))
            pending = None
    if pending is not None:
        raise ValueError('incomplete focus transaction')
    return groups


def visible(path, decoder='dsp'):
    if decoder not in ('sw','dsp'):
        raise ValueError('decoder')
    count = 0
    selected = False
    with path.open('rb') as stream:
        while line := stream.readline(65537):
            if len(line) > 65536:
                raise ValueError('long record')
            if not line.endswith(b'\n'):
                break
            r = json.loads(line)
            if r['event'] == 'start58':
                selected = r['decoder'] == decoder
            elif selected and r['event'] == ('ack' if decoder == 'dsp' else 'sw58') and r['lcd']['visible']:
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
