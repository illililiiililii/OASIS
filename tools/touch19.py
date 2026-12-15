"""OASIS passive icon transitions and touch provenance. No input injection."""
import argparse
import io
import json
from pathlib import Path
import time
import re

from feedback17 import rows, capture, gesture


def classify(image):
    if image.size != (800, 480):
        raise ValueError("Unexpected scanout geometry")
    tile = image.crop((22, 418, 66, 462)).convert('L')
    left = {(i % 44, i // 44) for i, v in enumerate(tile.tobytes()) if v > 150}
    count = len(left)
    groups = 0
    while left:
        groups += 1
        stack = [left.pop()]
        while stack:
            x, y = stack.pop()
            for adj in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                if adj in left:
                    left.remove(adj)
                    stack.append(adj)
    return (groups if 1 <= groups <= 10 else -1), count


def observe(run, dest, seconds):
    from PIL import Image
    path, = run.glob('gd13my-window-*.png')
    end = time.perf_counter() + seconds
    last = None
    with dest.open('x', encoding='ascii') as log:
        while time.perf_counter() < end:
            time.sleep(.15)
            try:
                stat = path.stat()
                data = path.read_bytes()
                if len(data) != stat.st_size or path.stat().st_mtime_ns != stat.st_mtime_ns:
                    continue
                with Image.open(io.BytesIO(data)) as img:
                    shape, count = classify(img)
            except (OSError, SyntaxError):
                continue
            if shape != last:
                print(json.dumps(dict(t=time.perf_counter(), groups=shape, pixels=count)), file=log, flush=True)
                last = shape


def trace(events, begin, end):
    labels = ('spi_', 'OASIS19 ', 'OASIS17 DOWN sent', 'OASIS17 UP sent')
    return [(round((e['t']-begin)*1000, 1), e['event']) for e in events
            if begin <= e['t'] <= end and e['event'].startswith(labels)]


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('run', type=Path)
    cli.add_argument('--watch', type=Path)
    cli.add_argument('--seconds', type=float, default=90)
    cli.add_argument('--summary', type=Path, help='per-run directory containing icon19 samples')
    args = cli.parse_args()
    if args.summary:
        events = rows(next(args.run.glob('*.boot16.jsonl')))
        result = capture(args.run)
        wire = next(args.run.glob('*.usb-host.log')).read_bytes()
        units = [(float(a),float(b),int(flags),int(n)) for a,b,flags,n in re.findall(
            rb'OASIS17 RX ([\d.]+) ([\d.]+) (\d+) (\d+)',wire)]
        if not units or result['protected_video_units'] != len(units):
            raise ValueError('Run on an idle or closed session')
        result['icons'] = {}
        for release in sorted(args.summary.glob('icon19*.release')):
            when = int(release.read_text().strip()) / 1e6
            samples = rows(release.with_suffix('.jsonl'))
            if not samples or not samples[0]['t'] <= when:
                raise ValueError('missing pre-input observation')
            origin = max(s['t'] for s in samples if s['t'] <= when)
            initial = next(s['groups'] for s in samples if s['t'] == origin)
            if initial not in (1,9):
                raise ValueError('unidentified icon')
            end = min(when + 60, next((e['t'] for e in events if e['t']>when and
                      e['event']=='i30 CE projection yielded'), when+60))
            # Use a two-second lookback for physical holds up to 1.35 s.
            # Do not assign an edge to a gesture with duplicate UP/DOWN.
            proof = gesture(events, samples, when, units, lookback=2)
            result['icons'][release.stem] = dict(initial=initial, timing=proof,
                transitions=[[round((s['t']-when)*1000,1),s['groups']] for s in samples if when < s['t'] < end],
                window_and_wire_ms_from_release=[[round((e['t']-when)*1000,2),e['ticks'],e['event']]
                  for e in events if when-2 < e['t'] < min(end,when+10)
                  and e['event'].startswith(('spi_', 'OASIS19 ', 'OASIS17 DOWN sent','OASIS17 UP sent'))])
        print(json.dumps(result,indent=2))
    elif args.watch:
        observe(args.run, args.watch, args.seconds)
    else:
        src, = args.run.glob('*.boot16.jsonl')
        events = rows(src)
        print(json.dumps(trace(events, events[0]['t'], events[-1]['t'])))
