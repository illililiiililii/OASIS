"""Negative control only. Count an exact partial pair without granting acquisition."""
from array import array
import json
import sys

from check181_rear import ROOT,TAG,digest,MEDIA95
from check96_copy_window import window,stock85


def describe(n):
    if not __debug__ or n!='1871':
        raise ValueError('only the recorded partial-pair control')
    root=ROOT/('rear'+n)
    evidence=json.loads((root/'rear187.json').read_bytes())
    assert not evidence['physical'] and evidence['layout']['result']==MEDIA95
    record=evidence['pc64']
    assert record['first8'].startswith('FAIL ') and record['returned'] and record['pairs']==64
    assert record['screens']['after']==record['screens']['back']
    folder=root/TAG
    trace=folder/'rear86.jsonl'
    assert record['sha256']==digest(trace)
    rows=list(map(json.loads,trace.read_bytes().splitlines()))
    request=rows[0]['ticks']
    finish=json.loads((folder/'completion89.json').read_bytes())
    assert request==finish['operator89'][2][2] and finish['navi_ready_at_R']
    pixels=stock85()
    positions=[i for i,v in enumerate(array('H',pixels)) if v==0xf818]
    assert len(positions)==360777
    view=window(folder,record|dict(profile='pc64-original-notice'),pixels,positions,rows,request)
    edges=[r for r in rows if r['event']=='camera75']
    assert [r['keys'] for r in edges]==[0]*6+[166868,168367]+[360777]*120
    assert [r['edge'] for r in view['overlap']]==['dma','w1c']
    assert all(r['seq']==4 and r['warning']==8005 and 0<r['guide']<15218 for r in view['overlap'])
    assert record['first']['seq']==4 and record['full']['seq']==5
    assert record['full']['warning']+record['full']['guide']==23223
    loader=json.loads((folder/'gc89.json').read_bytes())
    art,=[r for r in loader['events'] if r[0]==674 and request<=r[2]<request+view['full']]
    assert art[1]==1 and art[5]==0 and request<art[2]<=art[4]<=request+view['owner']
    return dict(**view,resource_start=art[2]-request,resource_return=art[4]-request,
                context=digest(folder/'input89.json'),black=3,partial=1,selected=False,
                evidence=evidence)


if __name__=='__main__':
    print(json.dumps(describe(*sys.argv[1:]),indent=2))
