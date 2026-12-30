"""Compare real CE resource reads with a fixed consent contact and separate AV observations."""
from hashlib import sha256
import json
import re

from check96_acquisition import DOC,ROOT
from check96_corners import analyze
from check97_media_pair import compare
from check97_rear_io import read_trace
from check96_matched import seek
from check95_av import TIMER_HZ


def cold(suffix):
    key='Matched96A010'+suffix+'26'
    path=ROOT/('rear96'+key)/('compare89sync'+key)
    observed=json.loads((DOC/('rear96'+key+'.json')).read_bytes())
    contact,position,rear=[a[2] for a in observed['inputs'][:3]]
    raw=(ROOT/('rear96matcheda010'+suffix.lower()+'1.out')).read_bytes()
    assert b'matched edges recorded '+key.encode() in raw
    def point(pattern):
        value,=re.findall(pattern,raw,re.M)
        return int(value)
    assert point(rb'^consent (\d+)\r?$')==contact
    ready=point(rb'^stage (\d+) \(True, 0, 0, 0, 0, 0\)\r?$')
    home=point(rb'^home milestone (\d+) \(1, 0, 0\)\r?$')
    snap=point(rb'^home milestone (\d+) \(1, 0, 1\)\r?$')
    assert contact<position<ready<home<snap<rear
    io=read_trace(key)
    media=(path/'mmc89.json').read_bytes()
    assert sha256(media).hexdigest()==io['trace']
    reads=json.loads(media)
    gc=(path/'gc89.json').read_bytes()
    data=json.loads(gc)
    assert data['version']==2 and data['bound'] and not data['active'] and not data['skipped']
    assert data['events'][0][0]=='bind'
    misses=[]
    for i,kind,a,mid,b,rc in data['events'][1:]:
        assert rc==0 and kind==1 and a<=b
        if not mid:
            continue
        lookup={name:(tick,value) for name,tick,value in mid}
        assert len(lookup)==len(mid)
        times=[a,*[t for _,t,_ in mid],b]
        assert times==sorted(times)
        assert lookup['0x4f18'][1]==0 and lookup['0x4fb8'][1]==lookup['0x33e8'][1]==1
        assert '0x500c' not in lookup
        misses.append((i,a,b,lookup['0x4fb8'][0]-lookup['0x4f18'][0]))
    start=seek.lab.DISK_START_LBA+2048+3072
    def window(lo,hi):
        assert not any(a<hi<b for _,a,b,_ in misses)
        rows=[r for r in misses if lo<=r[1]<hi]
        assert all(x[2]<=y[1] for x,y in zip(rows,rows[1:]))
        mm=[r for r in reads if lo<=r[0]<hi]
        fat=sum(max(0,min(l+n,start+9216)-max(l,start)) for t,l,n,_,_ in mm)
        return dict(ids=[i for i,*_ in rows],calls=len(rows),
                    loader_ticks=sum(b-a for _,a,b,_ in rows),body_ticks=sum(q[3] for q in rows),
                    span=[rows[0][1],rows[-1][2]] if rows else None,
                    media_sectors=sum(r[3] for r in mm),fat_sectors=fat)
    return dict(loader=sha256(gc).hexdigest(),reads=io['trace'],log=sha256(raw).hexdigest(),
                consent_contact=contact,position=position,ready=ready,home=home,snapshot=snap,
                before_consent=window(0,contact),before_position=window(contact,position),
                to_ready=window(position,ready),ready_to_R=window(ready,rear))


def screens():
    if not __debug__ or TIMER_HZ!=32768:
        raise ValueError('require original time base')
    matched=compare()
    assert matched==json.loads((DOC/'rear97-pair.json').read_bytes())
    assert matched['equal_screens']['consent'] and matched['equal_screens']['map']
    old,new=cold('Enhanced'),cold('Media')
    a,b=old['before_consent'],new['before_consent']
    assert a['ids']==b['ids'] and len(a['ids'])==72 and a['span'][0]==b['span'][0]
    assert old['to_ready']['ids']==[596] and not new['to_ready']['ids']
    # JSON carries the Pillow rectangle tuples as lists.
    av=json.loads(json.dumps(analyze(),allow_nan=False))
    assert av==json.loads((DOC/'media96.json').read_bytes())
    table=[]
    for side,number in (('before',9),('after',10)):
        source=(ROOT/f'av95-{number}/record.json').read_bytes()
        steps=av[side]['steps']
        items=[]
        for record,step in zip(json.loads(source)['rows'],steps,strict=True):
            assert record['frame']==step['frame'] and record['name']==step['step']
            assert record['updates']==step['changes']
            dispatch,drain=record['dispatched'][1],record['drained'][1]
            assert 0<dispatch<=drain
            first=last=None
            if record['updates']:
                first,last=record['first_change'][1],record['last_change'][1]
                assert drain<=first<=last
            else:
                assert 'first_change' not in record and 'last_change' not in record
            items.append(dict(step=step['step'],actual=step['actual'],expect=step['expected'],
                              drain=drain,first=first,last=last,host_last_ms=step['ms_to_last_change']))
        table.append(dict(side=side,sha256=sha256(source).hexdigest(),items=items))
    return dict(physical=False,hz=TIMER_HZ,old=old,media=new,
                saved_loader_ticks=a['loader_ticks']-b['loader_ticks'],
                saved_body_ticks=a['body_ticks']-b['body_ticks'],other_trial=table)


if __name__=='__main__':
    print(json.dumps(screens(),indent=2))
