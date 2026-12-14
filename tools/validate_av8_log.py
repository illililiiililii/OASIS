"""Correlate pre-recorded ARM-emulator read spans with independently read FAT chains."""
import argparse
import json
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('trace', type=Path)
    p.add_argument('layouts', type=Path)
    p.add_argument('--output', required=True, type=Path)
    args = p.parse_args()
    rows = [json.loads(line) for line in args.trace.read_text(encoding='utf-8').splitlines()]
    layout = json.loads(args.layouts.read_text(encoding='utf-8'))['rc5.img']
    target, = [x for x in layout['files'] if x['path'].casefold().endswith('/rbmedia_lit.gcf')]
    transitions = {x[2] for x in target['transitions']}
    reads = []
    for read in rows:
        if read.get('kind') != 'lock' or read.get('caller') != '0xc02c80e0' or read.get('elapsed', 0) < 1:
            continue
        spans = [x for x in rows if x.get('kind') == 'extent' and x['owner'] == read['owner']
                 and x['host'] - x['elapsed'] >= read['start'] and x['host'] <= read['host']]
        reads.append(dict(object=read.get('obj'), owner=read['owner'], offset=read.get('offset'),
                          size=read.get('request'), parent=read.get('parent'), host_seconds=read['elapsed'],
                          lock_enter_seconds=read.get('enter_s'),
                          extents_seconds=sum(x['elapsed'] for x in spans),
                          extent_ends=[x['last'] for x in spans],
                          matching_transition_ends=[x['last'] for x in spans if x['last'] in transitions]))
    result = dict(trace=args.trace.name, target_sha256=target['sha256'], transitions=sorted(transitions), reads=reads,
                  matched=sorted({n for r in reads for n in r['matching_transition_ends']}))
    with args.output.open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')


if __name__ == '__main__':
    main()
