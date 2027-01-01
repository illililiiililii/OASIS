"""Evaluate publication order in RAM. Never substitute an unbooted package for the tested kit."""
import json
from hashlib import md5
from struct import unpack_from,pack_into
from check_oasis93_stage import UP,BACK,PINS,OEM,OFFICIAL
from check_oasis93_side import (read,hashes,read_members,identify,RADIO,SIDE,TARGET,
                                OWN,sizes,budget)

APP='/application'
AV=APP+'/av'
NAV=APP+'/navi'
BT=APP+'/bt'
MANAGER=APP+'/ucomh_new.exe'
MAP=NAV+'/gddnavi.exe'
VIDEO=AV+'/libvideo.dll'
SYSTEM=AV+'/libsystem.dll'


def sort_key(name):
    group=name.rsplit('/',1)[0]
    order=(APP,BT,NAV,AV).index(group)
    if group==AV:
        return order,(VIDEO,SYSTEM,RADIO).index(name)
    if group==NAV:
        return order,int(name==MAP)
    return order,0


def repack(pair):
    if not __debug__ or identify(pair)!=PINS[0]:
        raise ValueError('fixed R15 PC input required')
    header,body=pair
    members=iter(read_members(header,body))
    head=bytearray(header[:0x120])
    streams=bytearray()
    groups=[]
    pos=0x120
    for _ in range(unpack_from('<I',head,0x100)[0]):
        size,data_size,count=unpack_from('<3I',header,pos)
        offset=pos+size-data_size
        entries=[]
        start=offset
        for _ in range(count):
            _,_,_,info,records=next(members)
            assert int(info['name_offset'],16)==offset+8
            end=int(records[-1]['header_md5_offset'],16)+32
            prefix=header[offset:int(records[0]['header_md5_offset'],16)]
            entries.append((prefix,records))
            offset=end
        assert pos+size==offset
        groups.append((header[pos:start],entries))
        pos+=size
    assert len(groups)==16 and pos==len(header) and next(members,None) is None
    assert [i for i,(_,entries) in enumerate(groups) if entries]==[1,10,11,12]
    names=list(hashes(pair))
    assert len(names)==18 and TARGET not in names
    folders=list(dict.fromkeys(p.rsplit('/',1)[0] for p in names))
    assert folders==[APP,AV,BT,NAV]
    for i in [*range(10),11,12,10,13,14,15]:
        stub,entries=groups[i]
        if not entries:
            head.extend(stub)
            continue
        folder=stub[16:].decode('utf-16le').rstrip('\0').casefold().removeprefix('/diska')
        assert folder==folders[[1,10,11,12].index(i)]
        keys=[p for p in names if p.rsplit('/',1)[0]==folder]
        head.extend(stub)
        for name,(prefix,records) in sorted(zip(keys,entries,strict=True),key=lambda r:sort_key(r[0])):
            head.extend(prefix)
            for record in records:
                start=int(record['header_md5_offset'],16)
                data=bytearray(header[start:start+32])
                src=int(record['offset'],16)
                assert unpack_from('<I',data,20)[0]==src
                pack_into('<I',data,20,len(streams))
                head.extend(data)
                streams.extend(body[src:src+record['packed_bytes']])
    assert len(head)==len(header) and len(streams)==len(body)
    head[0x28:0x38]=md5(head[0x38:]).digest()
    result=bytes(head),bytes(streams)
    check=hashes(result)
    assert check==hashes(pair) and list(check)==sorted(names,key=sort_key)
    assert list(check)[:2]==names[:2] and names[1]==MANAGER
    return result


def order_gaps(names):
    required={RADIO:(SIDE,SYSTEM,VIDEO),SYSTEM:(VIDEO,),
              MAP:tuple(NAV+'/'+n for n in ('i30usb.dll','i30aa.exe','i30nav.dll'))}
    gaps={}
    for key,items in required.items():
        for dep in items:
            n=names.index(dep)-names.index(key)
            if n>0:gaps[key.split('/')[-1]+' before '+dep.split('/')[-1]]=n
    return gaps


def verify():
    original=read(UP/'USB/GD13MY',PINS[0])
    after=repack(original)
    revised=sizes(after)
    stock=sizes(read(OEM/'GD13MY',OFFICIAL))
    restore=read(BACK/'USB/GD13MY',PINS[1])
    assert {k:v for k,v in ((stock|revised)|sizes(restore)).items() if k not in OWN}==stock
    old=sizes(original)
    assert budget(stock,revised)['margin']>=budget(stock,old)['margin']>=4250
    assert order_gaps(list(old)) and not order_gaps(list(revised))
    return dict(physical=False,release=False,applied=False,scope='in-memory order only, not power-safe',
                current=dict(pins=PINS[0],budget=budget(stock,old),gaps=order_gaps(list(old))),
                proposed=dict(pins=identify(after),budget=budget(stock,revised),gaps=order_gaps(list(revised))),
                early_delete_on_restore_still_required=True,unchanged_file_hashes=len(old))


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
