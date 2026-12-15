"""Offline integrity checks for saved guest trials, using no images or phone."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from oasis_aa_metrics import summarize


def verify(source):
    expected = summarize(source)
    if expected['decoder'] != 'dsp' or not __debug__:
        raise ValueError('requires a verified full DSP run and enabled assertions')
    base = json.loads((source/'aa.json').read_bytes())
    log = (source/'field-diagnostics.log').read_bytes()
    with TemporaryDirectory() as tmp:
        trial = Path(tmp)
        (trial/'field-diagnostics.log').write_bytes(log)
        for field, value in [
                (('tls',), False), (('display_released',), False),
                (('received',), 0), (('surfaces',0,'black'), False),
                (('surfaces',1,'consumed'), 0), (('surfaces',2,'packed'), False),
                (('surfaces',3,'irq_ack'), base['at_ack'][3]['ticks']+1),
                (('at_ack',1,'rgb_matches_au'), 1), (('at_ack',2,'decode_replies'), 1),
                (('at_ack',3,'exact'), False), (('at_ack',3,'rgb'), 'wrong'),
                (('at_ack',1,'planes',0,'uyvy'), 'wrong')]:
            data = deepcopy(base)
            node = data
            for key in field[:-1]:
                node = node[key]
            node[field[-1]] = value
            (trial/'aa.json').write_text(json.dumps(data), encoding='utf8')
            try:
                summarize(trial)
            except ValueError:
                continue
            raise AssertionError(field)
        (trial/'aa.json').write_text(json.dumps(base), encoding='utf8')
        for row in (b'dsp_fallback 6 1', b'vid_return_ok_unknown 0 1',
                    b'display_dropped_suppressed 1 0'):
            (trial/'field-diagnostics.log').write_bytes(log+b'\n999999 '+row+b'\n')
            try:
                summarize(trial)
            except ValueError:
                continue
            raise AssertionError(row)
    print('verified nominal trial and rejected 15 altered completion records')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', type=Path)
    verify(parser.parse_args().trial)
