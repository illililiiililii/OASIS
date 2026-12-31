"""Use the R1 menu-installed or restored APP, never a loose candidate overlay."""
from array import array
from hashlib import sha256
import json
import sys

from check89_sync import A011_MATCH
from check_a011_pair import folder,read,app_files,TARGET,MEDIA95,NOTICES
from check_a011_cycle import (HOME,VERSION,ORDER,SEED,check,record,validate,observe,lab,
                              commands,selection)


def enhanced_media():
    meta=record('enhanced')
    up=folder('enhanced')
    assert up.resolve(strict=True)==up
    pair=read(up/'USB/GD13MY',tuple(meta['archive']))
    data,=[v for k,v in app_files(*pair) if k.casefold()==TARGET]
    assert sha256(data).hexdigest()==meta['files'][TARGET]==NOTICES[MEDIA95]
    return data


def installed(name):
    if not __debug__ or name not in {v[0] for v in A011_MATCH.values()}:
        raise ValueError('checked A011 receipt required')
    profile=name.split('-')[1]
    restored=name.endswith('-undo')
    end='restore-cold' if restored else 'install-cold'
    dest=HOME/f'{VERSION}-{profile}-cycle1'
    receipt=dest/(end+'.json')
    if not receipt.is_file() or receipt.resolve(strict=True)!=receipt:
        raise ValueError('normal menu cold phase is not verified')
    item=record(profile)
    stock,target=({k:bytes.fromhex(d) for k,d in files.items()} for files in check(profile))
    actual=stock if restored else target
    if profile=='enhanced' and not restored:
        assert actual[TARGET]==sha256(enhanced_media()).digest()
    else:
        assert actual[TARGET]==stock[TARGET]
    replay=dest/'consent.json'
    assert replay.resolve(strict=True)==replay
    assert json.loads(replay.read_bytes())==commands(*selection(profile=='enhanced')[1])
    journals=[SEED]
    prior,seed=observe(journals,stock)
    assert seed['settings']==18 and seed['marker'] is None
    report=dict(version=VERSION,profile=profile,physical=False,seed=seed,
                pins=item['pins'],rollback_pins=item['rollback_pins'])
    for phase in ORDER[:ORDER.index(end)+1]:
        path=dest/phase/'writes.bin'
        saved=dest/(phase+'.json')
        assert all(p.resolve(strict=True)==p for p in (path,saved))
        journals.append((path,lab.file_hash(path)))
        report[phase]=validate(dest,phase,journals,stock,target,prior)
        assert json.loads(saved.read_bytes())==report
    cold=report[end]
    applied=report[end.replace('cold','applied')]
    assert cold['cold_menu'] and cold['marker'] is None and cold['overlay_sectors'][0]==0
    assert cold['app_count']==len(actual) and cold['raw']==applied['raw']
    assert cold['media']['runs']==applied['media']['runs']
    return journals,actual


def score(key,row):
    from check96_acquisition import DOC,ROOT
    from check96_copy_window import stock85,window
    from check89_camera import complete
    folder=ROOT/('rear96'+key)/('compare89sync'+key)
    prior=json.loads((DOC/'rear96Matched96Stock26.json').read_bytes())
    assert row['key']==key and row['physical'] is False
    assert row['dispatcher']==prior['dispatcher']
    assert [v[:2] for v in row['inputs']]==[v[:2] for v in prior['inputs']]
    raw=(folder/'rear86.jsonl').read_bytes()
    assert sha256(raw).hexdigest()==row['trace']
    events=list(map(json.loads,raw.splitlines()))
    partial=[(e['seq'],e['edge']) for e in events
             if e['event']=='camera75' and 0<e['keys']<360777]
    ready=row['map_ready'] and prior['map_ready']
    delta={}
    for k in ('first','full'):
        a,b=prior[k],row[k]
        delta[k]=b['tick']-a['tick'] if ready and a and b and a['during'] and b['during'] else None
    detail=None
    if row['full']:
        assert complete(row['full']) and row['full']['warning']+row['full']['guide']==23223
        assert row['record674']['sha256']==prior['record674']['sha256']
        pixels=stock85()
        positions=[i for i,v in enumerate(array('H',pixels)) if v==0xf818]
        assert len(positions)==360777
        detail=window(folder,row,pixels,positions,events,events[0]['ticks'])
    return dict(observation=row,copy=detail,partial=partial,delta_ticks=delta,
                same_map=row['screens']['map']==prior['screens']['map'],release=False)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2 or sys.argv[1] not in A011_MATCH:
        raise ValueError('one recorded R1 camera trial only')
    from check96_matched import audit
    key=sys.argv[1]
    print(json.dumps(score(key,audit(key)),indent=2,allow_nan=False))
