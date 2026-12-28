"""Separate pre-camera file traversal from a stock post-clear exception dump.
A guarded diagnostic comparison must never qualify as a product boot.
"""
import json
from hashlib import sha256
from check89_camera import acquisition, reconcile, stock85, match85
from check89_extent import ROOT, OUT, lab, expand
from check89_irqgap import audit as stalled


def collect(tag, guarded):
    folder=ROOT/tag
    hashes={}
    def read(name,lines=False):
        b=(folder/name).read_bytes()
        hashes[name]=sha256(b).hexdigest()
        return list(map(json.loads,b.splitlines())) if lines else json.loads(b)
    m=read('input89.json')
    assert m['mode']=='early89' and m['trace']=='trace' and not m['physical'] and m['files']==119
    dump=read('dump89.json')
    assert dump['guarded'] is guarded and dump['qualification'] is False
    d=read('ddi76.jsonl',True)
    rows=read('rear86.jsonl',True)
    mmc=read('mmc89.json')
    timeline=dump['events']
    assert all(a[0]<=b[0] for a,b in zip(timeline,timeline[1:]))
    req=rows[0]['ticks']
    clear,=[e for e in rows if e['event']=='clear']
    stop=clear['ticks']
    off=d[-4]['tick']
    assert req>=m['at'] and req<m['at']+100000 and 0<=stop-m['at']-1000000<100000
    assert d[-4]['op']=='pcr' and not d[-4]['on'] and off>stop
    assert [x['op'] for x in d[-3:]]==['release']*3
    ident=lambda x:(x['node'],x['offset'],x['length'])
    assert sorted(map(ident,d[:3]))==sorted(map(ident,d[-3:]))
    stores=[e for e in d if e['op']=='store']
    acks=[e for e in d if e['op']=='irq-clear']
    dma=stores[0]['tick']
    assert req<dma<stop<off and rows[-1]['event']=='end'
    fat=lab.DISK_START_LBA+2048+3072
    def reads(lo,hi):
        calls=[x for x in mmc if lo<=x[0]<hi]
        ids=[s-fat for _,a,n,*_ in calls for s in range(a,a+n) if fat<=s<fat+4608]
        return dict(transfers=len(calls),sectors=sum(c[2] for c in calls),
                    rb=sum(c[3] for c in calls),fat=len(ids),unique=len(set(ids)))
    initial=reads(req,dma)
    assert initial['unique']==len({c//128 for c in expand(m['runs'])})
    frames=[e for e in rows if e['event']=='camera75']
    raw=stock85()
    assert len(match85(rows,raw,camera88=True,all89=True))==len(frames)
    for f,x in zip(frames,d[8:8+len(frames)],strict=True):
        assert f['seq']==x['frames'] and x['tick']==f['tick75'] and f['video_number']==f['expected']
    try:
        acquisition([rows[0],*frames[:16],clear])
    except ValueError as e:
        gate=str(e)
    else:
        gate='observed'
    out=dict(tag=tag,product_qualified=False,hashes=hashes,request=req,clear=stop,
             request_to_dma=dma-req,off_after_clear=off-stop,stores=len(stores),acks=len(acks),
             first8=gate,returned=rows[-1]['returned'],navi_ready=dump['navi_ready'],
             completion=(folder/'completion89.json').is_file(),before_dma=initial,
             after_clear=reads(stop,off),events=timeline,rejected=dump['rejected'])
    if guarded:
        assert dump['rejected'].get('171',0)>0 and all(e[1]=='0x33b58' and e[2]==171 for e in timeline)
        out['handover']=reconcile(d,req,stop)
    else:
        assert not dump['rejected'] and timeline[0][2]==171
        assert [x[1] for x in timeline]==['0x33b58','0xc006b4b8','0xc006b574','0xc006b578','0xc006b59c','0xc006b5b8']
        rejection=stalled(tag)
        begin,end=[timeline[i][0] for i in (2,3)]
        gap=[x for x in stores if begin<=x['tick']<end]
        assert stop<begin<end<off and len(gap)==timeline[3][3]-timeline[2][3]
        assert not any(begin<=x['tick']<end for x in acks)
        assert timeline[3][4]==timeline[2][4] and timeline[3][5]==timeline[2][5]+1
        wake,=[e[0] for e in rejection['IST'] if e[1]=='0x20ac' and e[0]>0]
        assert gap[0]['frames']==rejection['trigger'] and gap[0]['tick']+wake>=end
        out.update(dump_ticks=end-begin,dma_during=len(gap),w1c_during=0,
                   return_to_ist=gap[0]['tick']+wake-end,blocked=rejection['blocked'],
                   dump_mmc=reads(begin,end),handover='FAIL')
    return out


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    a=collect('compare89dumpobserveA',False)
    b=collect('compare89dumpnullguardA',True)
    assert a['hashes']['input89.json']==b['hashes']['input89.json']
    out=dict(observe=a,guard=b,off_delta=a['off_after_clear']-b['off_after_clear'])
    path=OUT/'overlap.json'
    blob=(json.dumps(out,indent=2)+'\n').encode()
    if path.exists():assert path.read_bytes()==blob
    else:
        with path.open('xb') as f:f.write(blob)
    print('delta',out['off_delta'],'first8',a['first8'],b['first8'],'ready',b['navi_ready'])
