"""RAM-only bounds for keeping stock RBMedia intact. Never produce an update tree."""
import json
import sys
import zlib
from hashlib import sha256
from struct import pack,pack_into,unpack_from
from check_a011_readback import record
from check_a011_pair import (read,folder,selection,R14,OEM,OFFICIAL,TARGET,app_files,
                             hashes,sizes,budget,OWNED,RADIO)
from oasis89_native_gcf import LIMIT,unpack,index_layout
from oasis89_atlas import PROTECTED
from oasis91_rear import PRIORITY
from oasis92_notice import PINS,MEDIA95

BT='/application/bt/dhabiggui_lit.gcf'
SIDE='/application/av/ormedia_lit.gcf'


def compress(data,av):
    ix,n,h,shots=index_layout(data)
    assert n==(675 if av else 257)
    def at(blob,i):
        a=h+unpack_from('<I',blob,ix+i*20+16)[0]
        b=a+7+unpack_from('<I',blob,a+3)[0]
        assert h<=a<b<=len(blob)
        return a,blob[a:b]
    src=[at(data,i) for i in range(n)]
    order=sorted(range(n),key=lambda i:src[i][0])
    if av:assert tuple(order[:86])==PRIORITY
    protected={src[i][0] for i in set(PRIORITY)|PROTECTED} if av else set()
    out=bytearray(data[:h])
    moved={}
    packed=0
    cursor=h
    for i in order:
        a,item=src[i]
        if a not in moved:
            assert a==cursor and item[:3]==b'RC\x01' and item[11:13]==b'BM'
            cursor+=len(item)
            moved[a]=len(out)
            if a in protected and i in PRIORITY:assert a==len(out)
            if a not in protected and len(item)<=LIMIT+11:
                block=zlib.compress(item[11:],6)
                if len(block)+11<len(item):
                    item=b'RC\x08'+pack('<I',len(block)+4)+item[7:11]+block
                    packed+=1
            out.extend(item)
        pack_into('<I',out,ix+20*i+16,moved[a]-h)
    assert cursor==len(data) and index_layout(out)==(ix,n,h,shots)
    for i,(a,raw) in enumerate(src):
        pos,value=at(out,i)
        if a in protected:assert raw==value
        if av and i in PRIORITY:assert pos==a
        assert (unpack(value) if value[:3]==b'RC\x08' else value)==raw
    return dict(sha256=sha256(out).hexdigest(),before=len(data),after=len(out),
                clusters=(len(out)+511)//512,records=n,unique=len(moved),native=packed)


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed R14 geometry only')
    rel=record('enhanced',R14)
    old=read(OEM/'GD13MY',OFFICIAL)
    up=read(folder('enhanced',R14)/'USB/GD13MY',tuple(rel['archive']))
    _,roots,_,archives,_=selection(True)
    back=read(roots[1]/'USB/GD13MY',archives[1])
    files={k.casefold():v for k,v in app_files(*up)}
    assert hashes(up)=={k:sha256(v).hexdigest() for k,v in files.items()}
    assert sha256(files[TARGET]).hexdigest()==PINS[MEDIA95]
    assert SIDE not in hashes(old) and SIDE not in files
    path='/DiskA/Application/AV/RBMedia_lit.gcf'.encode('utf-16le')+bytes(2)
    assert files[RADIO].lower().count(path.lower())==1
    art,phone=compress(files[TARGET],True),compress(files[BT],False)
    stock,write,undo=map(sizes,(old,up,back))
    assert budget(stock,write)==rel['stages']['install'] and len(undo)==12
    assert len(OWNED)==6 and set(write)-set(undo)==OWNED
    groups={}
    for k,v in write.items():
        g=k.split('/')[2] if k.count('/')>2 else 'root'
        groups.setdefault(g,{})[SIDE if k==TARGET else k]=(
            art['clusters'] if k==TARGET else phone['clusters'] if k==BT else v)
    del undo[TARGET]
    assert hashes(back)=={k:v for k,v in hashes(old).items() if k in set(undo)|{TARGET}}
    change=groups['root']|groups['bt']|groups['av']|groups['navi']
    actual=stock|change
    assert len(actual)==126 and actual[TARGET]==stock[TARGET] and set(actual)-set(stock)==OWNED|{SIDE}
    released={k:v for k,v in actual.items() if k not in OWNED}
    clean={k:v for k,v in released.items() if k!=SIDE}
    assert clean|undo==stock
    return dict(version=R14,physical=False,installed=False,release=False,working_set=86,protected=sorted(PROTECTED),
        stock_retained_clusters=stock[TARGET],art=art,bt=phone,
        av_first=budget(stock,groups['root']|groups['av']|groups['bt']|groups['navi']),
        bt_first=budget(stock,change),existing_six_only=budget(released,undo),
        seventh_required=budget(clean,undo),extra_member=SIDE,rollback_originals=len(undo),
        matches_existing_inventory=False,executable_changed=False)


if __name__=='__main__':print(json.dumps(run(),indent=2))
