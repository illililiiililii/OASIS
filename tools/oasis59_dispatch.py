"""Aggregate .061 UI request/return probes. Excludes window IDs and user payloads."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys


def pair(events):
    stacks=defaultdict(list)
    finished=[]
    for row in events:
        key=row['owner'], row['sp']
        if row['pc']=='0x1bc98':
            stacks[key].append(row)
        elif row['pc']=='0x1bc9c' and stacks[key]:
            start=stacks[key].pop()
            finished.append((start, row['ticks']-start['ticks']))
    return finished,[r for stack in stacks.values() for r in stack]


def summarize(root):
    rows=list(map(json.loads,(root/'test.dispatch.jsonl').read_text().splitlines()))
    completed,pending=pair(rows)
    log=root.with_suffix('.log').read_text(encoding='utf-8',errors='replace').splitlines()
    actions=[]
    for line in log:
        match=re.match(r"op \['([a-z0-9-]+)'.*\] (\d+)$",line)
        if match:
            actions.append((match[1],int(match[2])))
    if not actions or actions[-1][0]!='end':
        raise ValueError('incomplete command log')
    result=[]
    for (op,start),(_,end) in zip(actions,actions[1:]):
        sent=[(r,t) for r,t in completed if start<=r['ticks']<end]
        missing=[r for r in pending if start<=r['ticks']<end]
        result.append(dict(op=op,window_ticks=end-start,
            returned=dict(Counter(str(r.get('route56')) for r,t in sent)),
            max_ticks=max((t for r,t in sent),default=None),
            outstanding=[r.get('route56') for r in missing]))
    return dict(trial=root.name,intervals=result,
                reverse=[list(map(int,re.findall(r'\d+',l.split('[')[-1]))) for l in log
                         if l.startswith('replay58 clear ')])


if __name__=='__main__':
    print(json.dumps([summarize(Path(arg)) for arg in sys.argv[1:]],indent=2))
