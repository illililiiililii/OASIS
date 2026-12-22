"""Summarize a local .061 pre-map release run without recording handles or phone data."""
import json
import re
import sys
from pathlib import Path


def review(folder):
    def rows(name):
        return [json.loads(x) for x in (folder/f'test.{name}.jsonl').read_text().splitlines()]
    log=folder.with_suffix('.txt').read_text(encoding='utf8',errors='replace')
    def tick(pattern):
        m=re.search(pattern,log,re.M)
        if not m: raise ValueError(pattern)
        return int(m[1])
    on=tick(r'^gear R (\d+)')
    clear=tick(r'^gear clear (\d+) ready False')
    off=tick(r'^capture off (\d+) before nav True')
    ready=tick(r'^stage (\d+) \(True,')
    if not (on < clear < off < ready and 'release lag ms' in log):
        raise ValueError('missing independent release')
    pending={}
    spans=[]
    for row in rows('dispatch'):
        key=row['owner'],row['sp']
        if row['pc']=='0x1bc98':
            if row['wm']!='0x4a' or not row['target'] or key in pending: raise ValueError('call mismatch')
            pending[key]=row
        elif row['pc']=='0x1bc9c':
            start=pending.pop(key)
            if start['ticks']<clear<=row['ticks']:
                spans.append(dict(start=start['ticks'],end=row['ticks'],target=start['window'],
                                  **{k:start[k] for k in ('route56','caller56') if k in start},
                                  irqs=row['irq']-start['irq'],host_ms=round((row['host']-start['host'])*1000)))
    ext=json.loads((folder/'test.extents.json').read_text())
    if ext['errors'] or ext['dropped'] or ext['pending'] or ext['unmatched'] or ext['starts']!=ext['ends']:
        raise ValueError('incomplete extent trace')
    bound=min([off]+[x['end'] for x in spans])
    last=clear
    overlap=0
    for x,y in sorted((r['start_ticks'],r['end_ticks']) for r in ext['records']):
        overlap+=max(0,min(y,bound)-max(x,last))
        last=max(y,last)
    return dict(on=on,clear=clear,capture_off=off,ready=ready,lag_guest_ms=(off-clear)*1000//32768,
                pending_at_clear=spans, unreturned_at_end=len(pending),interval_end=bound,
                observed_extent_ticks=overlap,extent_threshold_host_s=ext['threshold_s'],pairs=ext['ends'])


if __name__=='__main__':
    print(json.dumps(review(Path(sys.argv[1])),indent=2))
