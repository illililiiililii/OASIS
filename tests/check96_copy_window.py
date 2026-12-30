"""Relate actual DMA and IRQ acknowledgements to the stock copy, without retiming."""
from array import array
from hashlib import sha256
import json

from check96_acquisition import DOC,ROOT
from check89_sync import MATCH96
from check89_path import dispatch
from check89_phase import primary,stock85,bands


def timing(key,pixels,positions):
    assert key in MATCH96
    folder=ROOT/('rear96'+key)/('compare89sync'+key)
    assert folder.resolve(strict=True)==folder
    report=json.loads((DOC/('rear96'+key+'.json')).read_bytes())
    assert report['key']==key and not report['physical']
    assert report['context']==sha256((folder/'input89.json').read_bytes()).hexdigest()
    data=(folder/'rear86.jsonl').read_bytes()
    assert sha256(data).hexdigest()==report['trace']
    events=list(map(json.loads,data.splitlines()))
    request=events[0]['ticks']
    assert request==report['inputs'][2][2] and report['map_ready']
    return window(folder,report,pixels,positions,events,request)


def window(folder,report,pixels,positions,events,request):
    draw=(folder/'draw89.json').read_bytes()
    code=json.loads(draw)
    owner,=[r for r in code if r.get('pc')=='0x53780']
    msg,_=dispatch([r for r in code if r.get('pc')=='0x534e0'])
    start,end=[r for r in code if r.get('pc') in ('0x790e0','0x79104')]
    assert start['pc']=='0x790e0' and end['pc']=='0x79104'
    assert start['thread']==end['thread'] and owner['thread']==msg['thread']
    lo,hi=start['tick'],end['tick']
    assert request<=owner['tick']<=msg['tick']<=lo<hi
    warning,guides=bands(pixels)
    edges=[r for r in events if r['event']=='camera75']
    assert len(edges)==report['pairs']*2
    overlap=[]
    for i,r in enumerate(edges):
        assert (r['seq'],r['edge'])==(i//2+1,('dma','w1c')[i%2])
        if 0<r['keys']<len(positions):
            assert lo<=r['ticks']<=hi
        if lo<=r['ticks']<=hi:
            n,_=primary(pixels,positions,r,late=True)
            overlap.append(dict(seq=r['seq'],edge=r['edge'],elapsed=r['ticks']-lo,
                                copied=list(divmod(n,800)),warning=sum(x<n for x in warning),
                                guide=sum(x<n for x in guides)))
    return dict(profile=report['profile'],draw=sha256(draw).hexdigest(),verdict=report['first8'],
                first_dma=edges[0]['ticks']-request,owner=owner['tick']-request,
                to_message=msg['tick']-owner['tick'],message_to_copy=lo-msg['tick'],
                copy_start=lo-request,copy_end=hi-request,copy_ticks=hi-lo,
                full=report['full']['tick'],overlap=overlap)


if __name__=='__main__':
    import sys
    if not __debug__ or not sys.argv[1:]:
        raise ValueError('matched observations required')
    pixels=stock85()
    positions=[i for i,v in enumerate(array('H',pixels)) if v==0xf818]
    assert len(positions)==360777
    print(json.dumps([timing(k,pixels,positions) for k in sys.argv[1:]],indent=2))
