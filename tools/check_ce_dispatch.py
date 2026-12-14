"""Pair .061 uComH_New call sites by SP and distinguish pending sends."""
import argparse
import json
from pathlib import Path

START = {'0x1bc98': 'send', '0x1ea70': 'c9'}
END = {'0x1bc9c': 'send', '0x1ea74': 'c9'}


def inspect(rows):
    pending = {}
    spans = []
    last_host = last_uart = 0
    for row in rows:
        pc = row['pc']
        if row['host'] < last_host or row['uart'] < last_uart:
            raise ValueError('nonmonotonic trace')
        last_host, last_uart = row['host'], row['uart']
        sp = int(row['sp'], 16)
        if pc in START:
            key = START[pc], sp
            if key in pending:
                raise ValueError('overlapping calls at same SP')
            if pc == '0x1bc98' and (row['wm'] != '0x4a' or not row['target']):
                raise ValueError('not a targeted WM_COPYDATA')
            # c760 saves 16 bytes, bc64 saves 8 and reserves 12.
            nested = pc == '0x1bc98' and ('c9', sp + 36) in pending
            pending[key] = row, nested
        elif pc in END:
            kind = END[pc]
            if (kind, sp) not in pending:
                raise ValueError('unmatched return')
            before, nested = pending.pop((kind, sp))
            spans.append(dict(kind=kind, c9_nested=nested, sp=hex(sp),
                              offset=before['uart'], end=row['uart'],
                              ms=round(1000*(last_host-before['host']), 2),
                              irqs=row['irq']-before['irq']))
    return dict(spans=spans, pending=[r for r, _ in pending.values()])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace', type=Path)
    opt = parser.parse_args()
    result = inspect(json.loads(line) for line in opt.trace.read_bytes().splitlines())
    print(json.dumps(result, indent=2))
