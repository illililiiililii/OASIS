"""Verified 18-member RAM rebuild. No device parameters, mount or media output."""
import json
from hashlib import sha256
from check89_candidate import (FOLDERS,ARCHIVES,PINS,REPLACED,TARGET,OWNED,identify,digest,
                               hashes,app_files,load,read,OEM,OFFICIAL,charge)
from check89_artsize import pair
from oasis89_native_gcf import native
from oasis89_delta import _stream_table,COMPACT,HOME
WORK=HOME/'enhanced89slimA'
UP=HOME/'A010-compact18pc-PC-HOLD'
WITNESS=('9a9bb4a799b36b4f12005c036fcde98f17976c011dbcddca63ab7c721c8a900e',
         '6784a61830edacf5bc6210d36c16769d14fe090446b5137c158a7f53f0c8053e')
PIN=('12cc67ccd87e2a127b9e5f93d2fc60de3c49c8cbae01bc5392028575a710e8e5',
     '3918105eab4662f2dd57f8ed446c882ff82219333eaff9ed0ff7932abc3cb3a6')


def derive_pair():
    if not __debug__:raise ValueError('require all file witnesses')
    up,back=FOLDERS
    for p,pin in zip(FOLDERS,PINS,strict=True):
        assert p.resolve()==p and tuple(digest(p/f) for f in ('manifest.json','installed.json'))==pin
    base,undo=[load(p/'USB/GD13MY') for p in FOLDERS]
    assert (identify(base),identify(undo))==ARCHIVES
    stock=read(OEM/'GD13MY',OFFICIAL)
    photo,changed=native(*pair())
    assert sha256(photo).hexdigest()==COMPACT and len(changed)==646
    result=_stream_table(base,REPLACED|OWNED,{TARGET:photo},compact=True)
    orig=hashes(stock)
    now=orig|hashes(result)
    expect=json.loads((up/'installed.json').read_bytes())
    assert {k for k in now if now[k]!=expect[k]}=={TARGET}
    assert expect|{TARGET:COMPACT}==now and orig==json.loads((back/'installed.json').read_bytes())
    assert len(now)==125 and len(orig)==119 and set(hashes(undo))==REPLACED
    assert {k:v for k,v in (now|hashes(undo)).items() if k not in OWNED}==orig
    def charged(src):
        return {p.casefold():(len(b)+511)//512 for p,b in app_files(*src)}
    old,payload,rev=map(charged,(stock,result,undo))
    after=old|payload
    left={n:v for n,v in after.items() if n not in OWNED}
    assert left|rev==old and sum(after[k] for k in OWNED)==5687
    budget=charge(old,payload),max(charge(after,{}),charge(left,rev))
    print(identify(result),[len(f) for f in result],sum(after.values()),budget,flush=True)
    assert identify(result)==PIN and budget==(323418,323403)
    return result,now,undo,orig,budget


def only_install():
    # Reuse the existing *read-only* 12-original rollback without restaging it.
    archive,target,_,_,_=derive_pair()
    return ((archive,target),)


if __name__=='__main__':
    import sys
    if sys.argv[1:]==['--pc']:
        from check89_pair import stage
        stage(enhanced='compact')
    elif not sys.argv[1:]:derive_pair()
    else:raise ValueError('no device or media arguments')
