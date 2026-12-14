"""Correlate slow .061 reads to a pinned emulator file by FAT transitions."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
from pyfatfs.PyFatFS import PyFatFS
from av8_layout_control import SOURCE, TARGET
from summarize_av8 import summarize


def verify(path):
    if not __debug__:
        raise ValueError('Enable assertions')
    assert sha256(SOURCE.read_bytes()).hexdigest() == '65133ab6bca9e79794194a72c58d3ba59d86897538ec87db8b71ae9634885c29'
    with PyFatFS(str(SOURCE), read_only=True, offset=1048576) as fs:
        entry = fs._get_dir_entry(TARGET)
        clusters = list(fs.fs.get_cluster_chain(entry.get_cluster()))
        size = entry.filesize
        assert len(clusters) == 152767
        transitions = [b for a,b in zip(clusters,clusters[1:]) if b != a+1]
        assert len(transitions) == 16 and transitions[0] == 3
    trace, = path.glob('*.av8.jsonl')
    rows = [json.loads(line) for line in trace.read_bytes().splitlines()]
    run = summarize(path)
    outer = max(run['calls'],key=lambda c:c['elapsed'])
    (owner, delay), = outer['rx']
    reads = []
    for r in rows:
        if r.get('owner') != owner or r.get('caller') != '0xc02c80e0' or r['elapsed'] < 1:
            continue
        assert r['parent'] == '0xc02c2488'
        start = max(r['start'], r['host']-r['elapsed'])
        spans = [x for x in rows if x['kind']=='extent' and x['owner']==owner and
                 start <= x['host']-x['elapsed'] and x['host'] <= r['host']]
        assert all(x['status']==0 for x in spans)
        assert r['offset']+r['request'] <= size
        locks = [x for x in rows if x.get('parent')=='0xc02ce90c' and x['owner']==owner
                 and start <= x['start'] and x['host'] <= r['host']]
        reads.append(dict(obj=r['obj'],offset=r['offset'],length=r['request'],
                          elapsed=round(r['elapsed'],5),uart=r['uart'],
                          enter_ms=round(1000*r['enter_s'],4),
                          nested_enter_ms=round(1000*sum(x['enter_s'] for x in locks),4),
                          extent_s=round(sum(x['elapsed'] for x in spans),5),
                          ends=[x['last'] for x in spans]))
    assert len(reads)>=2 and len({r['obj'] for r in reads})==1
    matches = {c for r in reads for c in r['ends'] if c != 0xfffffff}
    assert matches <= set(transitions) and len(matches)>=4
    return dict(file_size=size,transitions=transitions,matched=sorted(matches),
                first_dispatch=outer,slow_reads=reads,uart=run['uart'])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('trace',type=Path)
    print(json.dumps(verify(p.parse_args().trace),indent=2))
