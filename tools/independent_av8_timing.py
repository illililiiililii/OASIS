"""Bound camera-ready host time from raw queue, UART bytes and sample offsets."""
import argparse
import json
from pathlib import Path


def inspect(folder):
    serial, = folder.glob('*.serial.log')
    stem = serial.name.removesuffix('.serial.log')
    def read_rows(kind):
        return [json.loads(line) for line in (folder / f'{stem}.{kind}.jsonl').read_text().splitlines()]
    events = read_rows('av8')
    queue, = [r for r in events if r['kind'] == 'queued' and r['key'] == 'reverse' and r['pressed']]
    data = serial.read_bytes()
    token = b'CamState=13'
    position = data.find(token, queue['uart'])
    if position < 0:
        raise ValueError('no camera-ready UART token after input')
    samples = read_rows('rear')
    left = [r['host'] for r in samples if r['uart'] <= position]
    right = [r['host'] for r in samples if r['uart'] >= position + len(token)]
    if not left or not right:
        raise ValueError('cannot bound token time')
    return {'queued_tick': queue['ticks'], 'queue_uart_offset': queue['uart'], 'ready_uart_offset': position,
            'host_lower_s': max(0, max(left) - queue['host']),
            'host_upper_s': min(right) - queue['host']}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folders', nargs='+', type=Path)
    p.add_argument('--output', required=True, type=Path)
    a = p.parse_args()
    with a.output.open('x', encoding='utf-8') as f:
        json.dump({folder.name: inspect(folder) for folder in a.folders}, f, indent=2)
        f.write('\n')
