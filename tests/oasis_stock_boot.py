"""Host-only regression. Pass --bridge and --lib as for oasis_stock_core.py."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from oasis_stock_core import run

parser = argparse.ArgumentParser(description=__doc__)
for key in ('--bridge', '--lib'):
    parser.add_argument(key, type=Path, required=True)


def check(args):
    args.cycles = 980000
    args.follow = True
    args.model = False
    args.request = None
    args.pa = 0x60100000
    cold = run(args)
    assert cold['faults'][0][:2] == ['0x83ef8de8', '0x1840000']
    args.model = True
    for pa in (0x60100000, 0x60210000):
        args.pa = pa
        r = run(args)
        assert not r['faults'] and r['reason'] == 'budget', r['faults']
        assert r['arm_result'] == 1
        assert r['shared'][:2] == ['0xabcd5678', '0x5a5a7c7c']
        assert any(row[1:7] == ['0x83ef8dd4', '0x3fffc', '0x83f21b04',
                                '0x83ef8dd4', '0x83eff840', '0x83d76928']
                   for row in r['checkpoints'])
        events = r['events']
        sequence = [
            ['0x83d99240', '0x83c00804', 4, '0x0'],
            ['0x83d992a4', '0x83c00804', 4, '0x5a5a7c7c'],
            ['0x83d9b874', '0x1844010', 4, '0x83c00804'],
            ['0x83da0964', '0x48094040', 4, 'read'],
            ['0x83d9bb1c', '0x1844018', 4, hex(pa)],
            ['0x83da0b3a', '0x4809410c', 4, '0x1'],
        ]
        start = 0
        for row in sequence:
            start = events.index(row, start) + 1
        print(hex(pa), 'stock reply, ARM accepted, queue consumed, IRQ enable')
    for request in (0, 0xabcd5679):
        args.request = request
        r = run(args)
        assert r['reason'] == 'budget' and r['shared'][1] == '0x0'
        assert not any(row[1] == '0x48094040' for row in r['events'])
        print(hex(request), 'no reply')


if __name__ == '__main__':
    check(parser.parse_args())
