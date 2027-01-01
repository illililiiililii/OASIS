"""Independent reread of the four local A011 virtual menu trees for a single pinned revision."""
import json
from hashlib import sha256
import sys

from check_a011_pair import (VERSION,R2,R3,R4,R5,R6,R7,R8,R9,R10,R11,R12,R13,R14,PREVIOUS,PROFILES,OWNED,OEM,OFFICIAL,folder,read,hashes,selection,
                             budget,sizes,TARGET,check_ini,digest,NEW,AAC,UI,NAV,
                             NOTICES,MEDIA95,app_files,PREFIX,verify_handoff,check_delta)
from check89_factory_cycle import members
from check88_cycle import lab,verify_inventory
from oasis88_package import DOC

PIN='01219ef94503a0dd450f822c4e45809e1e66813d453783af5099fb73a01b12b0'


REVISIONS={VERSION:PIN,
           R14:'a70c4b8c7d59ec7e146a7077ec6cd6c889641dbdc9ff73d3110d42da40d2565f',
           R13:'f451a96da457822df8916bf5e210d73e8752d352fb0f607c8e443a4da8d13411',
           R12:'1ef871f88e81e511bddfc13046568a77d91f28561426e00b9c075c04a01fb8fc',
           R11:'5cd84f9ee74b4e2083499ed70ef910b18be071f382136e1f8775202db8fc81d0',
           R10:'b1c4d028d02212895c03d27f2239efba8f23d59dd7582a9782aa173cbd3d940e',
           R9:'c8920cbf822d48f4cb4a64e18f7fbe7d104b2e49dd1f322d26bc107e8883ae29',
           R8:'51951ebbaa2bc748e8e6ef7af39ed60a8075177fff607c71ab3ec90770a9c8fa',
           R7:'8c6bb20f321f6cfb9c84b236c68752ad7c57aed2bbf8c361d499aebf6e3b0a81',
           R6:'4ed09534f61053ec4d508afdee402eff180016f8f131a0403e7c54279726c69a',
           R5:'eeeeb82c17bff2f3849d2197c7b8dd2534356840f384eff9e65a2ad69c094590',
           R4:'7382ff1f17836475285fc54d98bf24d02a0c31b9d65fc03de61988be53bfa634',
           R2:'a79aa6e2e63a00b013cfd7013c3581aea653efd88be89058200a79e67c7d2d44',
           R3:'82bc22e9fe21ff0665857b9373d6474bfb4876308a6f458588649b605f30685e'}


def record(profile,version=VERSION):
    if not __debug__ or profile not in PROFILES or version not in REVISIONS:
        raise ValueError('fixed virtual .061 profile required')
    raw=(DOC/'oasis91'/(version+'.json')).read_bytes().replace(b'\r\n',b'\n')
    assert sha256(raw).hexdigest()==REVISIONS[version]
    doc=json.loads(raw)
    assert doc['version']==version and not (doc['physical'] or doc['release'])
    return doc['profiles'][profile]


def verify_route(profile,receiver,nav):
    """Keep the installed route protocol paired with the enhanced UI.

    Inspect only the already pinned A011 files. A route token is neither a
    grant nor evidence that Bluetooth delivered sound to the speakers.
    """
    if not __debug__ or profile not in PROFILES:
        raise ValueError('checked A011 profile required')
    events=('OASIS.61.Service','OASIS.61.SW','OASIS.77.Monitor','OASIS.77.Wave',
            'OASIS.96.MusicBT','OASIS.96.MusicUSB','OASIS.96.MusicBT.GuideUSB')
    strings=('이번 연결   순정 Bluetooth','이번 연결   USB 음악','이번 연결   BT 음악 / USB 안내',
             '이번 연결   경로 미확인','다음 연결  Bluetooth','다음 연결  USB',
             'AA 점유 중','AA 미점유','음향 경로 및 미디어','Chime66','시동음 미리 보기')
    def has(blob,text):
        return (text+'\0').encode('utf-16le') in blob
    assert all(has(receiver,name) for name in events)
    assert not has(receiver,'OASIS.61.DSP')
    for text in events+strings:
        assert has(nav,text)==(profile=='enhanced'),text


def check(profile,version=VERSION):
    item=record(profile,version)
    enhanced=profile=='enhanced'
    _,roots,pins,_,changed=selection(enhanced)
    assert roots[1].name==item['rollback'] and list(pins[1])==item['rollback_pins']
    rollback,stock,down=members(1,enhanced)
    original=read(OEM/'GD13MY',OFFICIAL)
    assert stock==hashes(original) and len(stock)==119
    dest=folder(profile,version)
    assert dest.resolve(strict=True)==dest
    lab.MANIFEST[dest]=item['pins'][0]
    lab.verify_stage(dest)
    assert digest(dest/'installed.json')==item['pins'][1]
    final=json.loads((dest/'installed.json').read_bytes())
    if version in PREVIOUS:
        prior=folder(profile,PREVIOUS[version])/'installed.json'
        before=record(profile,PREVIOUS[version])
        assert prior.resolve(strict=True)==prior and digest(prior)==before['pins'][1]
        old_files=json.loads(prior.read_bytes())
        assert old_files.keys()==final.keys()
        check_delta(version,profile,before,item,{k for k in final if old_files[k]!=final[k]})
    model=dest/'USB/GD13MY'
    check_ini(model/'install.ini',False)
    info={n:(model/n).read_bytes() for n in ('install.crc','install.ini')}
    info['i30_2013.ver']=(model.parent/'i30_2013.ver').read_bytes()
    verify_inventory(OEM,model,info)
    pair=read(model,tuple(item['archive']))
    updates=hashes(pair)
    files={name.casefold():blob for name,blob in app_files(*pair)}
    if version in (R6,R7,R8,R9,R10,R11,R12,R13,R14):
        verify_handoff(files[PREFIX+'i30nav.dll'],version)
    verify_route(profile,files[PREFIX+'i30usb.dll'],files[NAV])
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
    from oasis_a011_release import expected_chains,expected_total
    assert sum(present[k] for k in OWNED)==item['owned_clusters']==expected_total(version)
    assert {k:present[k] for k in OWNED}==expected_chains(version)
    reduced={k:v for k,v in present.items() if k not in OWNED}
    assert item['stages']==dict(install=budget(old,up),before_release=budget(present,{}),
        no_release=budget(present,down),conditional_restore=budget(reduced,down))
    assert min(item['stages'][k]['margin'] for k in ('install','before_release','conditional_restore'))>0
    return stock,final


if __name__=='__main__':
    choices={():VERSION,('--r2',):R2,('--r3',):R3,('--r4',):R4,('--r5',):R5,('--r6',):R6,('--r7',):R7,('--r8',):R8,('--r9',):R9,('--r10',):R10,('--r11',):R11,('--r12',):R12,('--r13',):R13,('--r14',):R14}
    if tuple(sys.argv[1:]) not in choices:raise ValueError('fixed revision only')
    version=choices[tuple(sys.argv[1:])]
    for profile in PROFILES:
        stock,final=check(profile,version)
        print(profile,'verified virtual installer and matched rollback, 44 files each',len(stock),len(final),flush=True)
