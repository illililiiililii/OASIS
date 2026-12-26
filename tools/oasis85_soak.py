"""Attribute PC memory across complete replay series only. Not a leak oracle."""
import json
from pathlib import Path
from statistics import median
from oasis84_soak import series


def report(rows,cycles,frames,*,heap=False,trim=0,reset=False):
    result=series(rows,cycles,frames,mailbox=True,reset=reset)
    if trim and not 2<=trim<=cycles:
        raise ValueError('trim interval')
    def valid(*items):
        if any(type(x)!=int or x<0 for x in items):
            raise ValueError('invalid measurement')
    sampled=[]
    for i,row in enumerate(rows,1):
        if row['released84']!=7 or row.get('remaps85',0)!=(3*frames if reset else 0):
            raise ValueError('retirement or remap rejection count')
        m=row['memory85']
        valid(row['private'],m['code'],m['writable'],m['other'],m['blocks'],m['regions'])
        if not (m['writable'] and m['blocks'] and m['regions']):
            raise ValueError('missing private pages or Python objects')
        if heap!=('heap85' in row) or bool(trim and i%trim==0)!=('trim85' in row):
            raise ValueError('missing or extra heap observation')
        if heap:
            h=row['heap85']
            valid(h['allocated'],h['committed'],h['reserved'],h['slack'])
            if not (0<h['allocated']<=h['committed']<=h['reserved']
                    and h['committed']-h['allocated']==h['slack']):
                raise ValueError('inconsistent heap')
        if 'trim85' in row:
            t=row['trim85']
            valid(t['before'],t['after'],t['post']['writable'])
            sampled.append(dict(cycle=i,released=t['before']-t['after'],
                                writable_delta=m['writable']-t['post']['writable']))
    width=result['window']
    for section,keys in [('memory85',('code','writable','other','blocks','regions')),
                         ('heap85',('allocated','committed','reserved','slack') if heap else ())]:
        for key in keys:
            values=[r[section][key] for r in rows]
            result['resources'][key]=dict(early=median(values[:width]),late=median(values[-width:]),
                    low=min(values),peak=max(values),last=values[-1])
    result['windows']=[dict(start=i+1,end=i+width,**{
        k:median(r[k] if k in r else r['memory85'][k] if k in r['memory85'] else r['heap85'][k]
                 for r in rows[i:i+width])
        for k in ('private','writable','blocks')+(('allocated','committed') if heap else ())})
        for i in range(0,cycles-width+1,width)]
    result.update(released_objects=cycles*7,trim=sampled)
    if reset:
        result['remaps_rejected']=sum(r['remaps85'] for r in rows)
    return result


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('source',type=Path)
    p.add_argument('cycles',type=int)
    p.add_argument('frames',type=int)
    p.add_argument('--heap',action='store_true')
    p.add_argument('--reset',action='store_true')
    p.add_argument('--trim',type=int,default=0)
    args=vars(p.parse_args())
    rows=[json.loads(s) for s in args.pop('source').read_text(encoding='utf-8-sig').splitlines()]
    print(json.dumps(report(rows,**args),indent=2))
