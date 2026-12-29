"""Account for RBMedia loader hits and card traffic without treating elapsed time as a pass."""
from hashlib import sha256
from itertools import pairwise
import json

from check95_media import ROOT,audit


def analyze(number,letter):
    result=account(number,letter)
    assert result['in_flight']==0
    return result


def account(number,letter):
    screen=audit(number,letter)
    folder=ROOT/('av95-'+number)
    raw=(folder/'track.json').read_bytes()
    trial=json.loads(raw)
    gcf=trial['gcf']
    assert gcf['bound'] and not gcf['skipped'] and gcf['version']==2
    assert gcf['events'][0][0]=='bind'
    fat,end=(trial['layout'][k] for k in ('fat','end'))
    assert end-fat==9216
    reads=trial['reads']
    assert reads and all(a[0]<=b[0] for a,b in pairwise(reads))
    rows=json.loads((folder/'record.json').read_bytes())['rows']
    steps=[('boot',0)]+[(r['name'],r['issue_tick'])for r in rows]
    calls=gcf['events'][1:]
    spans=[]
    for i,k,a,mid,b,rc in calls:
        assert 0<=i<675 and k in (1,8) and b>=a and rc==0
        if not mid:
            continue
        by={s:(t,v) for s,t,v in mid}
        assert len(by)==len(mid) and [a,*[t for s,t,v in mid],b]==sorted([a,*[t for s,t,v in mid],b])
        assert by['0x33e8'][1]==1 and by['0x4f18'][1]==0 and by['0x4fb8'][1]==1
        if k==8:
            assert by['0x500c'][1]==0 and i not in (177,178,674)
        else:
            assert '0x500c' not in by
        spans.append((a,b,i))
    def counts(left,right):
        subset=[r for r in reads if left<=r[0]<right]
        return dict(requests=len(subset),rb=sum(r[3] for r in subset),
                    fat=sum(max(0,min(end,lba+n)-max(fat,lba))for _,lba,n,_,_ in subset),
                    all_sectors=sum(r[2] for r in subset))
    results=[]
    for (name,t),(_,until) in pairwise(steps+[('end',1<<53)]):
        assert until>t
        loads=[dict(id=i,at=a-t,ticks=b-a,**counts(a,b))for a,b,i in spans if t<=a<until]
        results.append(dict(step=name,tick=t,loads=loads,**counts(t,until)))
    assert sum(len(r['loads'])for r in results)==len(spans)
    assert sum(r['requests']for r in results)==len(reads)
    return dict(track=sha256(raw).hexdigest(),screen=screen,layout=trial['layout'],in_flight=gcf['active'],
                calls=len(calls),misses=len(spans),hits=len(calls)-len(spans),steps=results)


def plan(report):
    # Keep the validated three rear records first. Load actual artwork in
    # first-use order. This is a new PC-only experiment, not a camera pass.
    ids=[m['id'] for r in report['steps'] for m in r['loads']]
    assert len(ids)==report['misses'] and 674 not in ids
    return list(dict.fromkeys([178,177,674,*ids]))


def solo():
    from PIL import Image,ImageChops
    folder=ROOT/'av95-3'
    result=audit('3','c')
    rows=json.loads((folder/'record.json').read_bytes())['rows']
    dmb,position,current,back=rows[6:10]
    assert dmb['updates']==0 and dmb['elapsed']>=67 and result['steps'][6]['same_frame_as_prior']
    assert dmb['samples'][-1]['read']==3052032
    assert all(s['dma']==0 and s['tuner']==[0,0] for s in dmb['samples'])
    assert result['mismatch']==['dmb','dmb-current','fm1-back','position3']
    assert back['updates']==0 and back['frame']==current['frame']
    from check95_media import BODIES
    hits=[s for s in position['samples']if s.get('body')==BODIES['dmb']]
    assert hits[0]['when'][0]==161.035
    with Image.open(folder/'dmb-current.png') as im,Image.open(ROOT/'av95-1/fm1-current.png') as prior:
        diff=ImageChops.difference(prior,im).crop((0,80,800,480))
        assert diff.getbbox()==(64,80,737,152)
        delta=sum(pixel!=(0,0,0)for pixel in diff.get_flattened_data())
        assert delta==48
    return dict(screen=result,first_input_drained=dmb['drained'],last_sample=dmb['samples'][-1],
                first_change_after_next_press=position['first_change'],
                first_dmb_after_next_press=hits[0]['when'],unknown_difference=delta)

def baseline():
    d=account('4','d')
    assert d['track']=='e88ab2b2a9edd0fd8b02a86c1f42cd8dc545f1ebd4bbde50f3a994fd8609ac4b'
    assert d['in_flight']==1 and d['calls']==d['misses']==84
    assert d['screen']['mismatch']==['dmb','position2','dmb-current','fm1-back','position3','fm1-current']
    assert all(r['same_frame_as_prior'] and r['changes']==0 for r in d['screen']['steps'][6:10])
    assert all(r['fat']==0 for r in d['steps'][2:7])
    assert [r['fat']for r in d['steps'][7:11]]==[871,786,884,902]
    assert plan(d)[75:]==[589,29,33,167,123,64,497,80,117,528]
    assert len(d['steps'][0]['loads'])==72
    return d


def sequence():
    from check89_layout import av_order
    d=baseline()
    boot=av_order('boot')
    observed=plan(d)
    assert observed[:75]==boot[:75] and boot[75:]==[596]
    order=list(dict.fromkeys([*boot,*observed]))
    assert len(order)==86 and order[:3]==[178,177,674]
    return order


def preflight():
    from check89_artsize import pair
    from oasis89_hot import SOURCE89,reorder
    from retheme_gd13my_gcf import index_layout
    from struct import unpack_from
    data=pair()[1]
    prefix=sequence()
    result=reorder(data,SOURCE89,prefix=prefix)
    ix,n,head,_=index_layout(result)
    offsets=[head+unpack_from('<I',result,ix+20*i+16)[0] for i in range(n)]
    assert sorted(range(n),key=offsets.__getitem__)[:len(prefix)]==prefix
    return dict(source=SOURCE89,result=sha256(result).hexdigest(),records=n,
                bytes=len(result),prefix=prefix,end=sorted(offsets)[len(prefix)])


if __name__=='__main__':
    import sys
    print(json.dumps(analyze(*sys.argv[1:]),indent=2,allow_nan=False))
