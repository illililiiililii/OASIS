"""Bounded CE check. Preserve the release, first pairs and 23,223 foreground pixels."""
from pathlib import Path
from check81_composition import validate_app
from oasis79_order import read


def resolve(lookups):
    """Use the pinned stock PE, never trust an inferred export name."""
    from struct import unpack_from
    from oasis66_stock import module
    image,off=module('coredll.dll')
    base,total,count,functions,names,ordinals=unpack_from('<6I',image,off+16)
    if off!=0x72270:
        raise ValueError('stock export directory')
    output={}
    comparisons=0
    for key,hits in lookups.items():
        if '/' not in key:
            continue
        va,rva,index=key.split('/')
        i=int(index)
        if va!='40010000' or int(rva,16)!=off or not 0<=i<count or hits<=0:
            raise ValueError('unexpected export')
        p=unpack_from('<I',image,names+4*i)[0]
        ordinal=unpack_from('<H',image,ordinals+2*i)[0]
        if ordinal>=total or not unpack_from('<I',image,functions+4*ordinal)[0]:
            raise ValueError('unbound export')
        name=image[p:image.index(0,p)].decode('ascii')
        if (name,base+ordinal) not in (('ImmGetKeyboardLayout',1769),('ImmSetActiveContext',806)):
            raise ValueError('review new export')
        output[name]=hits
        comparisons+=(i+1)*hits
    if not output or sum(output.values())!=lookups['calls'] or lookups['returns']!=lookups['calls']:
        raise ValueError('incomplete lookup')
    return output,comparisons


def summary(events,first):
    lead,window=[e for e in events if e['kind']=='window83']
    caller,=[e for e in events if e['kind']=='caller83']
    enter,leave=[e for e in events if e.get('pc') in ('0x26c24','0x26c28')]
    if (enter['pc']!='0x26c24' or enter['args'][1:]!=[0xffffffff,800,0] or
            not leave['args'][0] or not caller['owner'] or
            not first<=lead['tick']==caller['tick']==enter['tick']<leave['tick']==window['tick']):
        raise ValueError('unpaired SetWindowPos')
    result={}
    for stage,record,start in [('lead',lead,first),('position',window,enter['tick'])]:
        owners=dict(record['owners'])
        if (record['stage']!=stage or not record['samples'] or not record['units'] or
                record['tail']<0 or any(n<0 for n in owners.values()) or
                len(owners)!=len(record['owners']) or sum(owners.values())+record['tail']!=record['units']):
            raise ValueError('incomplete observations')
        result[stage]=dict(ticks=record['tick']-start, samples=record['samples'],
            caller_pct=round(100*owners.get(caller['owner'],0)/record['units'],2),
            unknown=owners.get('?',0),tail=record['tail'],units=record['units'],
            runs=record['changes'],lookups=dict(record.get('lookups',[])))
    return result


if __name__=='__main__':
    import sys
    for tag in sys.argv[1:]:
        folder=Path(tag)
        copy=validate_app(folder)['copy_ticks']
        events,_,frames=read(folder)
        stats=summary(events,frames[1]['ticks'])
        for stage in stats.values():
            if 'inclusive_units' in stage['lookups']:
                stage['symbols'],stage['expected_comparisons']=resolve(stage['lookups'])
        print(folder.name,copy,stats)
