"""In-memory placement feasibility only. No installer, file mutation or resource publication."""
from collections import Counter
from hashlib import sha256
import json
import zlib

from check89_artsize import DOC,make,spans,xor,bitmap_layout
from oasis89_atlas import BLOCK,MAX,ABS,DELTA,KEEP
from oasis29_interlock import LIMIT,FLOOR
from check98_atlas import PIN


def reserve(size):
    if not __debug__ or not isinstance(size,int) or size<=0:
        raise ValueError('positive whole-byte candidate required')
    used=(size+511)//512
    profiles={}
    for profile in ('base','enhanced','select89','first89','delta89','factory89'):
        v=json.loads((DOC/'oasis89'/('normal-'+profile+'.json')).read_bytes())
        assert v['kind']==profile and len(v['pins'])==7
        margins=[]
        for i,k in enumerate(('install-prepared','install-applied','restore-prepared','restore-applied')):
            assert v[k]['pin']==v['pins'][(1,2,4,5)[i]]
            peak=v[k]['budget']['0']['peak']
            assert 0<peak and not peak%512 and peak//512<=LIMIT-2-FLOOR
            margins.append(LIMIT-2-FLOOR-peak//512-used)
        profiles[profile]=margins
    return dict(bytes=size,clusters=used,headroom=profiles)


def predict(raw,distance):
    if not 0<distance<len(raw):
        raise ValueError('bad pixel stride')
    return xor(raw,bytes(distance)+raw[:-distance])


def inverse(data,distance):
    # Prefix XOR within a single block. Never reference a preceding resource.
    while distance<len(data):
        data=predict(data,distance)
        distance*=2
    return data


def model():
    if not __debug__:
        raise ValueError('checked build required')
    before,after,atlas=make()
    assert sha256(atlas.data).hexdigest()==PIN
    base=reserve(len(atlas.data))
    payload=set()
    ops=Counter()
    total=0
    for ident,start,a,b in spans(before,after):
        offset,n,_,_,first=atlas.pictures[ident]
        lo,hi,_,_,stride=bitmap_layout(before,start)
        assert (offset,offset+n)==(lo,hi)==(a,b)
        for j,i in enumerate(range(a,b,MAX)):
            p,length,op=BLOCK.unpack_from(atlas.data,atlas.index+BLOCK.size*(first+j))
            end=min(b,i+MAX)
            old,new=before[i:end],after[i:end]
            total+=len(old)
            if op==KEEP:
                assert old==new
                ops['keep']+=1
                continue
            best=atlas.data[atlas.start+p:atlas.start+p+length]
            delta=op==DELTA
            assert op in (ABS,DELTA)
            distance=0
            if best not in payload:
                for use_delta,raw in ((False,new),(True,xor(old,new))):
                    for step in (2,2*stride):
                        if step>=len(raw):
                            continue
                        candidate=zlib.compress(predict(raw,step),9)
                        if len(candidate)<len(best) or candidate in payload:
                            best,delta,distance=candidate,use_delta,step
                        if best in payload:
                            break
                    if best in payload:
                        break
            stream=zlib.decompressobj()
            out=stream.decompress(best,len(new)+1)
            assert len(out)==len(new) and stream.eof and not stream.unused_data and not stream.unconsumed_tail
            if distance:
                out=inverse(out,distance)
            assert (xor(out,old) if delta else out)==new
            ops[('difference' if delta else 'direct')+('_prior_pixel' if distance==2 else '_prior_row' if distance else '')]+=1
            assert len(best)<=MAX
            payload.add(best)
    assert total==72819484 and sum(ops.values())==2618
    return dict(physical=False,model=True,profile_pin=PIN,limit=LIMIT,floor=FLOOR,
                original=base,estimated=reserve(atlas.start+sum(map(len,payload))),
                bytes_checked=total,blocks=ops,unique=len(payload))


if __name__=='__main__':
    print(json.dumps(model(),indent=2))
