"""Independent reread of the four local A011-R1 virtual menu trees."""
import json
from hashlib import sha256
import sys

from check_a011_pair import (VERSION,PROFILES,OWNED,OEM,OFFICIAL,folder,read,hashes,selection,
                             budget,sizes,TARGET,check_ini,digest,NEW,AAC,UI,NAV,
                             NOTICES,MEDIA95)
from check89_factory_cycle import members
from check88_cycle import lab,verify_inventory
from oasis88_package import DOC

PIN='01219ef94503a0dd450f822c4e45809e1e66813d453783af5099fb73a01b12b0'


def record(profile):
    if not __debug__ or profile not in PROFILES:
        raise ValueError('fixed virtual .061 profile required')
    raw=(DOC/'oasis91'/(VERSION+'.json')).read_bytes().replace(b'\r\n',b'\n')
    assert sha256(raw).hexdigest()==PIN
    doc=json.loads(raw)
    assert doc['version']==VERSION and not (doc['physical'] or doc['release'])
    return doc['profiles'][profile]


def check(profile):
    item=record(profile)
    enhanced=profile=='enhanced'
    _,roots,pins,_,changed=selection(enhanced)
    assert roots[1].name==item['rollback'] and list(pins[1])==item['rollback_pins']
    rollback,stock,down=members(1,enhanced)
    original=read(OEM/'GD13MY',OFFICIAL)
    assert stock==hashes(original) and len(stock)==119
    dest=folder(profile)
    assert dest.resolve(strict=True)==dest
    lab.MANIFEST[dest]=item['pins'][0]
    lab.verify_stage(dest)
    assert digest(dest/'installed.json')==item['pins'][1]
    final=json.loads((dest/'installed.json').read_bytes())
    model=dest/'USB/GD13MY'
    check_ini(model/'install.ini',False)
    info={n:(model/n).read_bytes() for n in ('install.crc','install.ini')}
    info['i30_2013.ver']=(model.parent/'i30_2013.ver').read_bytes()
    verify_inventory(OEM,model,info)
    pair=read(model,tuple(item['archive']))
    updates=hashes(pair)
    assert updates.keys()==changed|OWNED and final==stock|updates and len(final)==125
    assert all(updates[k]==h for k,h in item['files'].items())
    assert updates[AAC]==NEW and {k for k in stock if stock[k]!=final[k]}==changed
    if enhanced:
        assert updates[TARGET]==NOTICES[MEDIA95] and updates[NAV]==UI
    else:
        assert TARGET not in updates
    assert rollback=={k:stock[k] for k in changed}
    assert {k:v for k,v in (final|rollback).items() if k not in OWNED}==stock
    old,up=sizes(original),sizes(pair)
    present=old|up
    assert sum(present[k] for k in OWNED)==item['owned_clusters']==5716
    reduced={k:v for k,v in present.items() if k not in OWNED}
    assert item['stages']==dict(install=budget(old,up),before_release=budget(present,{}),
        no_release=budget(present,down),conditional_restore=budget(reduced,down))
    assert min(item['stages'][k]['margin'] for k in ('install','before_release','conditional_restore'))>0
    return stock,final


if __name__=='__main__':
    if sys.argv[1:]:raise ValueError('no external input')
    for profile in PROFILES:
        stock,final=check(profile)
        print(profile,'verified virtual installer and matched rollback, 44 files each',len(stock),len(final),flush=True)
