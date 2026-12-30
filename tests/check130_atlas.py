"""Run an alternative direct-pack consumer with the original corruption suite."""
import json
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

from check101_arm import direct,review,make,occupied,margin,SIZE,PIN,DOC
from check99_atlas import MAX


def candidate():
    Direct,tuned,data,_,_=direct()
    reference=json.loads((DOC/'rear101-arm.json').read_bytes())
    assert sha256(tuned.encode()).hexdigest()==reference['compiled_header']
    old="""                for (uint32_t j=0;j<n/4;j++) out[j]^=scratch[j];
                op=(op-3)&1u;"""
    new="""                av130_merge(out,scratch,in,n/4,(op-3)&1u);
                op=0;"""
    assert tuned.count(old)==1 and Direct.probe.count(tuned)==1
    src=(Path(__file__).resolve().parents[1]/'src/ce/experiments/atlas130.h').read_text(encoding='utf8')
    header=tuned.replace('#include <stdint.h>','#include <stdint.h>\n'+src).replace(old,new)
    class Fused(Direct):
        probe=Direct.probe.replace(tuned,header)
    return Fused,data,reference,header


def run():
    if not __debug__:raise ValueError('checked ARM consumer only')
    Fused,data,control,header=candidate()
    parts=occupied(Fused.probe)
    budget=margin(SIZE,sum(parts.values()),0)
    assert budget==control['headroom_with_probe'] and min(budget)>0
    before,after,base=make()
    outcome=review(before,after,base,data,PIN,SIZE,Fused)
    extra={'compiled_header','allocated_sections','headroom_with_probe','conditional_select_clusters'}
    assert outcome=={k:v for k,v in control.items() if k not in extra}
    offsets=[]
    for a,n,_,_,first in base.pictures.values():
        for i in range((n+MAX-1)//MAX):
            k=first+i
            op=unpack_from('<I',data,16+24*646+8*k+4)[0]>>16
            if op>=3 and (op-3)&1:
                offsets.append((k,min(n-i*MAX,MAX)))
    assert len(offsets)==len(set(k for k,_ in offsets))==336
    payload=sum(v for _,v in offsets)
    return dict(physical=False,installed=False,virtual_ce=False,source=sha256(header.encode()).hexdigest(),
                reference=control['compiled_header'],matched=outcome,linked_xor_blocks=len(offsets),
                stage_read_bytes_avoided=payload,stage_write_bytes_avoided=payload,
                text_bytes=[control['allocated_sections']['.text'],parts['.text']],headroom=budget)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
