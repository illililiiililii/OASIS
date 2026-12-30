"""Full isolated ARM decoding of the notice candidate with original AV99 rejection cases."""
from hashlib import sha256
import json

from check130_atlas import candidate,occupied,margin,SIZE
from check89_artsize import pair,spans,xor
from check99_atlas import _review
from oasis89_atlas import Atlas,build
from oasis92_notice import opaque,KEYS,layout,SOURCE89,PINS
from oasis92_notice_pack import repack,DIRECT


BASE='3f359efc5e76a51606a0bd0750785202609cb4fc91aefb8ae59db4d1a9f282f5'
PACK='8eb5b044d26400b4a934d871272c71ef4d16e34ff5e6bb0af2842f9a0ad4a6c8'


def run():
    if not __debug__:
        raise ValueError('checked consumer only')
    Fused,control,prior,header=candidate()
    before,art=pair()
    after=opaque(art)
    a,b=layout(before)
    assert (a,b)==layout(art)==layout(after)
    def keys(data):
        words=memoryview(data)[a:b].cast('H')
        return sum(v in KEYS for i,v in enumerate(words) if i%674!=673)
    assert [keys(d) for d in (before,art,after)]==[0,48,0]
    for invalid in (before,after,art[:-1]):
        try:
            opaque(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError('unexpected enhanced input accepted')
    base=Atlas(build(before,after,spans(before,after),xor),BASE)
    data=repack(control,after)
    assert len(data)==2048727 and sha256(data).hexdigest()==PACK
    size=f'AV99_BYTES={SIZE}'
    assert header.count(size)==Fused.probe.count(size)==1
    class Notice(Fused):
        probe=Fused.probe.replace(size,f'AV99_BYTES={len(data)}')
    parts=occupied(Notice.probe)
    budget=margin(len(data),sum(parts.values()),0)
    assert budget==prior['headroom_with_probe'] and min(budget)>0
    result=_review(before,after,base,data,PACK,len(data),Notice)
    assert result['output']==PINS[SOURCE89] and prior['pack']==DIRECT
    for key in ('images','bytes_checked','protected','extra_calls','total_calls','source_checks',
                'scratch','bad_descriptors','recovery','invalid_scratch','extra_decoded_bytes'):
        assert result[key]==prior[key]
    return dict(reference=DIRECT,bytes_before=SIZE,bytes_after=len(data),base=BASE,
                compiled_probe=sha256(Notice.probe.encode()).hexdigest(),source_keys=0,
                prior_keys=48,notice_keys=0,headroom=budget,matched=result)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
