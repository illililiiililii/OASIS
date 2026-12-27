"""Join full virtual camera store/IRQ/ownership traces with the shorter LCD window."""
from copy import deepcopy
from hashlib import sha256
import json
from check88_camera import ROOT,DOC

BASE=0x84177000
SIZE=1440*576
TAGS=('87before','87app','88paired','88release','88user','88visitb','88visit')


def reconcile(rows,request,clear):
    def identity(x):
        return x['node'],x['offset'],x['length']
    assert all(a['tick']<=b['tick'] for a,b in zip(rows,rows[1:]))
    starts=rows[:3]
    assert len(set(map(identity,starts)))==3 and len({x['node'] for x in starts})==3
    for i,x in enumerate(starts):
        assert x['op']=='alloc' and x['length']==SIZE and x['pa']==BASE+i*SIZE
        assert x['shape']==[11,2,720,576,720,576] and x['tick']>=request
    assert [x['op'] for x in rows[3:8]]==['ba0','pcr','slots','address','pcr']
    assert not rows[4]['on'] and rows[7]['on'] and rows[7]['pa']==BASE
    assert rows[5]['slots']==[BASE+i*SIZE for i in range(4)]
    assert rows[-4]['op']=='pcr' and not rows[-4]['on'] and rows[-4]['tick']>=clear
    assert all(x['op']=='release' for x in rows[-3:])
    assert sorted(map(identity,starts))==sorted(map(identity,rows[-3:]))
    assert len(rows[8:-4])>=128 and len(rows[8:-4])%2==0
    stores=rows[8:-4:2]
    for seq,(st,irq) in enumerate(zip(stores,rows[9:-4:2],strict=True),1):
        assert st['op']=='store' and irq['op']=='irq-clear' and st['on'] and irq['on']
        assert st['pa']==irq['pa']==BASE and st['frames']==irq['frames']==seq
        assert st['irq']==seq-1 and irq['irq']==seq and st['status']==256 and irq['status']==0
        dma=st['dma']
        assert int(dma['address'],16)==BASE and dma['height']==576 and dma['pitch']==1440
        assert dma['height']*dma['pitch']==SIZE
    assert rows[-4]['frames']==len(stores) and rows[-4]['irq']==len(stores)
    return dict(alloc=starts[0]['tick']-request,dma=stores[0]['tick']-request,
                store_irq_pairs=len(stores),stores_after_clear=sum(x['tick']>clear for x in stores),
                last_store_after_clear=stores[-1]['tick']-clear,
                pcr_off_after_clear=rows[-4]['tick']-clear,release_after_clear=rows[-1]['tick']-clear)


def rejects(rows,request,clear):
    def check(bad):
        try:
            reconcile(bad,request,clear)
        except AssertionError:
            return
        raise AssertionError('bad trace accepted')
    for i,k,v in [(8,'pa',BASE+3*SIZE),(-4,'on',True),(-1,'node',0),(9,'irq',2)]:
        bad=deepcopy(rows)
        bad[i][k]=v
        check(bad)
    check(rows[:-1])
    check(rows+rows[8:10])
    check(rows[:9]+rows[10:])


def run():
    if not __debug__: raise ValueError('assertions required')
    out={}
    for tag in TAGS:
        folder=ROOT/('compare'+tag)
        edges=(folder/'rear86.jsonl').read_bytes()
        summary=json.loads((DOC/'oasis88'/('camera-'+tag+'.json')).read_bytes())
        assert summary['source']==sha256(edges).hexdigest() and summary['closed']
        assert summary['returned'] and summary['first8'].startswith('FAIL ')
        data=(folder/'ddi76.jsonl').read_bytes()
        rows=list(map(json.loads,data.splitlines()))
        inputs=(summary['request'],summary['clear'])
        item=reconcile(rows,*inputs)
        rejects(rows,*inputs)
        item['ddi_sha256']=sha256(data).hexdigest()
        assert item['dma']==summary['states'][0]['ticks'] and item['alloc']==summary['allocation']
        complete=summary['first_complete']
        item['complete_after_dma']=complete['ticks']-item['dma'] if complete else None
        if complete is None:
            fields=[e for e in map(json.loads,edges.splitlines()) if e['event']=='camera75']
            assert len(fields)==128 and all(e['number'] is None and e['keys']==0 for e in fields)
            item['last_black_after_dma']=fields[-1]['tick75']-rows[8]['tick']
        print(tag,item['stores_after_clear'],item['complete_after_dma'],flush=True)
        out[tag]=item
    return out


if __name__=='__main__':
    payload=(json.dumps(run(),indent=2)+'\n').encode()
    dest=DOC/'oasis88/handover.json'
    if dest.exists():
        assert dest.read_bytes()==payload
    else:
        with dest.open('xb') as stream:stream.write(payload)
