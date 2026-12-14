"""Match queued inputs, UART observations and nested dispatch intervals. No serial text exported."""
import argparse
import json
from pathlib import Path


def summarize(folder):
    serial, = folder.glob('*.serial.log')
    raw = serial.read_bytes()

    def rows(name):
        trace = serial.with_name(serial.name.replace('.serial.log', '.' + name + '.jsonl'))
        return [json.loads(line) for line in trace.read_bytes().splitlines()]

    events = rows('av8')
    queue = [e for e in events if e['kind'] == 'queued']
    if [(e['key'], e['pressed']) for e in queue] != [
            ('dmb', True), ('dmb', False), ('reverse', True), ('reverse', False)]:
        raise ValueError('Incomplete panel run')
    samples = rows('rear')
    receiver = rows('receiver')
    locks = [e for e in events if e['kind'] == 'lock']
    output = dict(queue=[[e['ticks'], e['uart']] for e in queue], calls=[], uart={})
    for name, index, token in [('dmb', 0, b'[E0 02 1B 03 00 0A 0A]'),
                               ('reverse', 2, b'[E0 03 95 04 00 0A 0A]'),
                               ('ready', 2, b'CamState=13'),
                               ('off', 3, b'[E0 03 95 00 00 0A 0A]')]:
        q = queue[index]
        pos = raw.find(token, q['uart'])
        if pos < 0:
            raise ValueError('Missing ' + name)
        lo = max(s['host'] for s in samples if s['uart'] <= pos)
        hi = min(s['host'] for s in samples if s['uart'] >= pos + len(token))
        output['uart'][name] = [pos, round(max(lo-q['host'], 0), 3), round(hi-q['host'], 3)]
    pending = {}
    for e in rows('dispatch'):
        key = e.get('owner'), e['sp']
        if e['pc'] == '0x1bc98':
            pending.setdefault(key, []).append(e)
        if e['pc'] != '0x1bc9c' or not pending.get(key):
            continue
        a = pending[key].pop()
        start, end = a['host'], e['host']
        if end < queue[0]['host']:
            continue
        rx = [r for r in receiver if start <= r['host'] <= end and r['pc'] == '0x208a4']
        spans = [l for l in locks if start <= l['host'] and l['start'] <= end]
        longest = max(spans, key=lambda l:l['elapsed'], default=None)
        if end-start < 0.25 and not any(a['uart'] <= raw.find(
                b'[CBase] ImmediateMsgProc devID (0xe0) FCode '+cmd, a['uart']) < e['uart']
                for cmd in (b'0x1b', b'0x95')):
            continue
        # Calls under different locks can nest. Measure the union per owner.
        covered = {}
        for owner in {l['owner'] for l in spans}:
            until = start
            total = 0.0
            for l in sorted((r for r in spans if r['owner'] == owner), key=lambda r:r['start']):
                stop = min(l['host'], end)
                total += max(0.0, stop-max(until,l['start']))
                until = max(until,stop)
            if total >= 0.25:
                covered[owner] = round(total,4)
        output['calls'].append(dict(sender=key[0], uart=[a['uart'], e['uart']], covered=covered,
            elapsed=round(end-start, 4), irq=e['irq']-a['irq'],
            rx=[[r['owner'],round(r['host']-start, 4)] for r in rx],
            overlaps=len(spans), longest=None if not longest else
            [longest['owner'], longest['prior'], longest['caller'], round(longest['elapsed'],4)]))
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('traces', nargs='+', type=Path)
    for path in parser.parse_args().traces:
        print(json.dumps(dict(run=path.name, **summarize(path))))
