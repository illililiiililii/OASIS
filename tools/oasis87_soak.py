"""Separate live replay, idle tail and other current-process native thread observations."""
from collections import Counter
import json
from pathlib import Path
import sys
from oasis86_soak import report


def inspect(rows,count):
    result=report(rows,count,36,require_ranges=True)
    if any('endpoints87' in row for row in rows):
        from oasis87_endpoints import summarize
        result['descriptor_and_reply_observations']=summarize(rows)
    modules=Counter()
    persistence=Counter()
    last=0
    def sample(row):
        nonlocal last
        if not (last<=row['seconds']<float('inf') and type(row['handles']) is int
                and type(row['private']) is int and min(row['handles'],row['private'])>0):
            raise ValueError('invalid release sample')
        last=row['seconds']
        found=set()
        for entry in row['other']:
            idx=entry['sample_id']
            if (entry['python'] is not False or type(idx) is not int or idx<=0 or idx in found
                    or entry['cpu_ms']<0 or not entry['module']):
                raise ValueError('missing, duplicate or live Python worker')
            found.add(idx)
        return row['other']
    for index,row in enumerate(rows,1):
        if ('idle87' in row)!=(index==count):
            raise ValueError('idle tail only on last cycle')
        for entry in sample(row['threads87']):
            modules[entry['module']]+=1
            persistence[entry['sample_id']]+=1
    ended=rows[-1]['threads87']
    tail=rows[-1]['idle87']
    if len(tail)!=6:
        raise ValueError('missing idle snapshots')
    for stamp,row in zip((0,1,5,15,35,65),tail,strict=True):
        sample(row)
        if row['seconds']-tail[0]['seconds']+0.05<stamp:
            raise ValueError('truncated idle window')
    result['host_observation']=dict(
        sample_count=count,release_elapsed_seconds=ended['seconds'],
        native_entry_samples=dict(modules),max_observations_per_sample_id=max(persistence.values(),default=0),
        release=ended,idle=tail,
        limit='Host entry modules, not ownership. IDs can be recycled. Last row includes idle; no physical DSP.')
    return result


if __name__=='__main__':
    path,cycles=sys.argv[1:]
    raw=Path(path).read_text(encoding='utf-8-sig')
    if not raw.endswith('\n'):
        raise ValueError('incomplete line')
    print(json.dumps(inspect(list(map(json.loads,raw.splitlines())),int(cycles)),indent=2))
