"""Aggregate sampled AAC service times only. Never export a raw phone trace."""
import json
from statistics import median


def partition(rows):
    # O50 retains adjacent DATA pairs every 32 packets, not a dense timeline.
    # Reject any intervening control, second stream, missing marker or epoch.
    samples=[]
    for group in zip(rows,rows[1:],rows[2:],rows[3:],rows[4:]):
        data,pcm,adts,ack,nxt=group
        if ([tuple(r[2:5]) for r in group] !=
            [(1,4,0),(11,4,4096),(8,0,1),(2,4,0x8004),(1,4,0)]):
            continue
        if not (all(r[9]==data[9] for r in group[:4]) and nxt[9]==data[9]+1
                and nxt[7]==data[7]+1 and nxt[8]==data[8] and data[5]==adts[5]+10):
            continue
        if any(b[i]<a[i] for a,b in zip(group,group[1:]) for i in (0,1)):
            continue
        samples.append((data,pcm,ack,nxt))
    if not samples:
        raise ValueError("No complete adjacent AAC sample")
    result={'pairs':len(samples)}
    for name,i,k in [('host_ms',0,1),('guest_ms',1,1000/32768)]:
        result[name]={label:round(median((s[b][i]-s[a][i])*k for s in samples),3)
                      for a,b,label in ((0,1,'data_to_pcm'),(1,2,'pcm_to_ack'),
                                         (2,3,'ack_to_data'),(0,3,'data_to_data'))}
    return result


if __name__=='__main__':
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('log',type=Path)
    with p.parse_args().log.open(encoding='utf8',errors='replace') as f:
        records=[json.loads(line[11:]) for line in f if line.startswith('timeline50 ')]
    if len(records)!=1:
        p.error('Need one trial')
    print(json.dumps(partition(records[0]),indent=2))
