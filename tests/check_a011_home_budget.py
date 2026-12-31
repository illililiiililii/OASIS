"""R11 enhanced-only RAM sizing of the guarded AV. No staging or media path."""
import json
import sys

from check_a011_handoff import reference
from check_a011_pair import (RADIO,RADIO10,OEM,OFFICIAL,folder,selection,budget,read,hashes,
                             sizes,OWNED,digest,checksum,_stream_table,identify)
from check_a011_radio import R11,blobs,record


def review():
    if not __debug__ or sys.argv[1:]:
        raise ValueError('fixed R11 rehearsal only')
    profile='enhanced'
    baseline=record(profile,R11)
    old,new,nav,_=blobs(R11)
    for name,n in [('r11-transport-guard',66),('r11-open-all',54)]:
        evidence=reference(name)
        assert evidence['version']==R11 and not evidence['physical'] and not evidence['installed']
        assert evidence['nav']==checksum(nav) and evidence['candidate']['fresh']==n
        assert checksum(old)==RADIO10==evidence['baseline']['sha256']
        assert checksum(new)==evidence['candidate']['sha256'] and len(new)==evidence['candidate']['size']
    src=folder(profile,R11)
    path=src/'installed.json'
    assert digest(path)==baseline['pins'][1]
    before=json.loads(path.read_bytes())
    pair=read(src/'USB/GD13MY',tuple(baseline['archive']))
    files=hashes(pair)
    assert baseline['files'].items()<=files.items() and files[RADIO]==RADIO10
    edited=_stream_table(pair,set(files),{RADIO:new})
    assert hashes(edited)==files|{RADIO:checksum(new)}
    _,sources,pins,archives,changed=selection(True)
    back=sources[1]
    assert back.name==baseline['rollback'] and list(pins[1])==baseline['rollback_pins']
    assert tuple(digest(back/n) for n in ('manifest.json','installed.json'))==pins[1]
    undo=read(back/'USB/GD13MY',archives[1])
    original=read(OEM/'GD13MY',OFFICIAL)
    stock=hashes(original)
    assert len(stock)==119 and stock|files==before and len(before)==125
    assert changed|OWNED==set(files) and len(changed)==12 and len(OWNED)==6
    assert hashes(undo)=={k:stock[k] for k in changed}
    after=stock|hashes(edited)
    assert {k:v for k,v in (after|hashes(undo)).items() if k not in OWNED}==stock
    initial,prior,update,down=map(sizes,(original,pair,edited,undo))
    assert list(prior)==list(update) and update==prior|{RADIO:prior[RADIO]+1}
    def model(active):
        present=initial|active
        retained={k:v for k,v in present.items() if k not in OWNED}
        assert sum(present[k] for k in OWNED)==baseline['owned_clusters']
        return dict(install=budget(initial,active),before_release=budget(present,{}),
                    no_release=budget(present,down),conditional_restore=budget(retained,down))
    assert model(prior)==baseline['stages']
    stages=model(update)
    assert all(0<=x['peak']-baseline['stages'][key]['peak']<=1 for key,x in stages.items())
    assert all((v['margin']<0)==(k=='no_release') for k,v in stages.items())
    return dict(version=R11,profile=profile,physical=False,installed=False,release=False,staged=False,
                candidate=checksum(new),original_bytes=list(map(len,pair)),bytes=list(map(len,edited)),
                header_payload_sha256=identify(edited),original_stages=baseline['stages'],stages=stages,
                owned=baseline['owned_clusters'],changed=[RADIO],expected_restored=len(stock))


if __name__=='__main__':
    print(json.dumps(review(),indent=2,allow_nan=False))
