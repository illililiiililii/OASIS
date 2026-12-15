"""OASIS offline cross-check for the three return16 bench reversals."""
import json
from pathlib import Path
from sys import argv
from av13_report import report


def check(folder):
    def read(name):
        return [json.loads(s) for s in (folder / (name+'.jsonl')).read_bytes().splitlines()]

    av, trace, touch = map(read, ('av13', 'boot16', 'touch'))
    if any(b['t'] < a['t'] for a, b in zip(trace, trace[1:])):
        raise ValueError('trace time reset')
    edges = [r['t'] for r in av if r['event'] in ('on', 'off')]
    results = report(av)
    if [r['edge'] for r in results] != ['on','off']*3:
        raise ValueError('expected three pairs')
    for i in range(0, 6, 2):
        on, off = results[i:i+2]
        if not on['two_new_samples'] or on['numbers'][0] == on['numbers'][1] or not off['aa_restart_and_changes']:
            raise ValueError('camera or output evidence missing')
        lcd = next(t for t in on['timeline'] if t['event']=='lcd')
        change = next(t for t in off['timeline'] if t['event']=='changed')
        end = edges[i+1]+(change['host_ms']+.01)/1000
        tokens = [r for r in trace if edges[i] <= r['t'] < end]
        expected = ['i30 CE projection yielded']
        grant = 'i30 CE projection resumed'
        if i:
            expected += [grant, 'OASIS16 STOP projected', 'FF10: closed',
                         'R15: STOP after regrant', 'OASIS16 START empty',
                         'R15: START on authorized surface', grant]
        else:
            expected += ['OASIS16 STOP other', 'FF10: closed', grant, 'OASIS16 START request']
        expected += ['FF10: first 800x480', 'FF10: DD accepted']
        events = [r for r in tokens if r['event']!='FF10: GDI fallback']
        if [r['event'] for r in events] != expected or not events[0]['t'] < edges[i+1] <= events[1]['t']:
            raise ValueError('unexpected focus sequence')
        late = round((events[2]['t']-events[1]['t'])*1000,2) if i else None
        print('host ms', lcd['host_ms'], change['host_ms'], 'late STOP', late)
    before, tap, after = touch
    if not (end < before['t'] < tap['release_us']/1e6 < after['t'] and
            before['groups']==9 and after['groups']==1):
        raise ValueError('missing icon transition')
    print('sampled icon change ms', round(after['t']*1000-tap['release_us']/1000,2))


if __name__ == '__main__':
    check(Path(argv[1]))
