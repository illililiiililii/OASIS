"""Strict pre-existing first-eight verdict plus secondary attribution beyond pair 64."""
from pathlib import Path
import json
from hashlib import sha256
from check88_handover import ROOT, reconcile
from check87_coverage import stock85, acquisition, bands, match85
from oasis88_package import DOC
from oasis75_camera import STOCK_KEY_PIXELS,STOCK_PRIMARY


def complete(point):
    # Seeing the number and the two protected bands is not evidence that
    # every bottom scanline was copied to the primary surface.
    return (point['keys']==STOCK_KEY_PIXELS and point['warning']==8005
            and point['guide']==15218 and point['count_match'] is True)


def explain(folder):
    if not __debug__:
        raise ValueError('enable assertions')
    def read(name):
        return json.loads((folder/(name+'.json')).read_bytes())
    meta=read('input89')
    completion=read('completion89')
    data=(folder/'rear86.jsonl').read_bytes()
    rows=list(map(json.loads,data.splitlines()))
    request=rows[0]['ticks']
    clear,=[e for e in rows if e['event']=='clear']
    assert rows[0]['edge']=='request' and rows[-1]['event']=='end'
    assert 0<=request-meta['at']<100000 and 0<=clear['ticks']-meta['at']-1000000<100000
    f=[e for e in rows if e['event']=='camera75']
    ddi=list(map(json.loads,(folder/'ddi76.jsonl').read_bytes().splitlines()))
    bus=reconcile(ddi,request,clear['ticks'])
    raw=stock85()
    upper,guides=bands(raw)
    evidence=match85(rows,raw,camera88=True,all89=True)
    visible=[]
    for field,verified,ack in zip(f,evidence,ddi[8:8+len(f)],strict=True):
        assert field['tick75']==ack['tick'] and field['seq']==ack['frames']
        assert field['video_number']==field['expected']
        n=verified['rows']*800+verified['column']
        point=dict(seq=field['seq'],edge=field['edge'],tick=field['tick75']-request,
                   keys=field['keys'],warning=sum(i<n for i in upper),guide=sum(i<n for i in guides),
                   count_match=field['expected']==field['number'])
        if complete(point):
            assert n==384000 and field['primary565']==STOCK_PRIMARY
        if not visible or any(point[k]!=visible[-1][k] for k in ('keys','count_match','warning','guide')):
            visible.append(point)
    assert len(evidence)==len(f)
    try:
        acquisition([rows[0],*f[:16],clear])
    except ValueError as e:
        if str(e) not in ('missing acquisition evidence','incomplete stock camera foreground','unverified LCD'):
            raise
        verdict='FAIL '+str(e)
    else:
        verdict='pass'
    def first(pred):
        return next((r for r in visible if pred(r)),None)
    assert len(upper)==8005 and len(guides)==15218
    full=first(complete)
    def io(a,b):
        req=[r for r in mmc if a<=r[0]<b]
        return dict(requests=len(req),sectors=sum(x[2] for x in req),rb_sectors=sum(x[3] for x in req),
                    host_ns=sum(x[4] for x in req))
    mmc=read('mmc89')
    assert all(a[0]<=b[0] for a,b in zip(mmc,mmc[1:]))
    diag=[(p['tick']-request,p['pc'],p['thread']) for p in read('draw89') if 'pc' in p]
    return dict(profile=meta['profile'],mode=meta['mode'],input=meta['at'],trace=meta['trace'],
                breaks=len(meta['runs'])-1,request=request,clear=clear['ticks'],bus=bus,hash=sha256(data).hexdigest(),
                first8=verdict,first_image=first(lambda r:r['keys']>0),first_number=first(lambda r:r['count_match']),
                full=full,changes=visible,pairs=len(f)//2,returned=rows[-1]['returned'],
                boot_io=io(0,request),before_dma=io(request,request+bus['dma']),
                post_dma=io(request+bus['dma'],request+full['tick'] if full else clear['ticks']),
                gear_io=io(request,clear['ticks']),draw=diag,completion=completion)


if __name__=='__main__':
    import sys
    for tag in sys.argv[1:]:
        assert tag.startswith('compare89') and tag.isalnum()
        result=explain(ROOT/tag)
        print(tag,result['first8'],result['first_image'],result['full'],result['post_dma'],flush=True)
        p=DOC/'oasis89'/(tag+'.json')
        b=(json.dumps(result,indent=2)+'\n').encode()
        if p.exists():
            assert p.read_bytes()==b
        else:
            with p.open('xb') as stream:
                stream.write(b)
