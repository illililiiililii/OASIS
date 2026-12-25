"""Summarize a failed first-eight run without treating it as a display pass."""
import json
import sys
from pathlib import Path
from oasis80_composition import report
from oasis79_order import read


def evidence(folder):
    result=report(folder)
    g,_,r=read(folder)
    events=[e for e in g if e['kind']=='producer']
    binding,begin,off,on,enabled,invalidated,fill,draw,copy,done=events
    if [int(s['pc'],16) for s in events]!=[0x53780,0x5314c,0x53168,0x5317c,0x53180,
                                         0x53194,0x78d38,0x78db4,0x790e0,0x79104]:
        raise ValueError('unrecognized renderer sequence')
    for field in ('owner','renderer','node'):
        if not binding[field] or any(e[field]!=binding[field] for e in events):
            raise ValueError('different '+field)
    if (begin['lr']!='0x53558' or begin['args']!=[binding['owner'],2,1]
            or any(e['count']!=1 or e['layers']!=1 or e['buffered']!=1 or e['painted']!=0 for e in events)
            or [e['flags'] for e in events]!=[2]*4+[3]*6):
        raise ValueError('unexpected state')
    if (off['args']!=[binding['node'],0,0] or on['args']!=[binding['node'],1,0]
            or draw['args'][:2]!=[binding['node'],fill['args'][0]]):
        raise ValueError('different visibility or target')
    first=next(e['tick75'] for e in r if e['event']=='camera75' and e['edge']=='dma')
    visible=next(e['tick75'] for e in r if e['event']=='camera75' and e['number'] is not None)
    first_key=next(e['tick'] for e in g if e['kind']=='write' and e['key'])
    if not binding['tick']<=first<begin['tick']<=enabled['tick']<=invalidated['tick']<=fill['tick']<=draw['tick']<=copy['tick']<=first_key<=done['tick']<=visible:
        raise ValueError('unexpected order')
    result['producer']={e['pc']:[e['tick'],e['flags']] for e in events}
    result['breakdown_ticks']=[begin['tick']-first,draw['tick']-begin['tick'],copy['tick']-draw['tick'],
                               first_key-copy['tick'],visible-first_key]
    inner=[e for e in g if e['kind']=='layer80']
    if inner:
        if ([e['pc'] for e in inner]!=['0x7f014','0x78290','0x78294','0x78db8','0x78dec','0x79090']
                or [e['depth'] for e in inner]!=[48,104,104,0,0,0]):
            raise ValueError('different layer path')
        enter,call,back,ret,_,_=inner
        ticks=[draw['tick'],*[e['tick'] for e in inner],copy['tick']]
        if (sorted(ticks)!=ticks or call['args']!=enter['args']
                or call['args']!=[draw['args'][1],0,0] or back['args'][0]!=1 or ret['args'][0]!=1):
            raise ValueError('layer draw failed or target changed')
        result['layer_ticks']={e['pc']:e['tick'] for e in inner}
        result['transparent_ticks']=back['tick']-call['tick']
    return result


if __name__=='__main__':
    result=evidence(Path(sys.argv[1]))
    print(json.dumps(result,indent=2))
    sys.exit(2 if result['failures'] else 0)
