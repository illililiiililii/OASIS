"""Reopen a complete A010 normal-menu path (never accept the OASIS 88 marker fixture)."""
from hashlib import sha256
import json
import sys
from check88_live import paths, expected, PARTNERS, SEED, PREF, lab, HOME
from check87_audit import check_step
from check87_cycle import observe,baseline
from check88_report import numeric
from check89_tail import analyze
from gates46_return import read_disk
from av9_inventory import snapshot
from oasis88_package import DOC,TARGET


def installed89():
    from oasis89_hot import PAIR89
    from oasis88_package import rear89_root
    f=rear89_root()/'installed.json'
    data=f.read_bytes()
    assert sha256(data).hexdigest()==PAIR89[1]
    return {k:bytes.fromhex(v) for k,v in json.loads(data).items()}


def rear89(final):
    from oasis89_hot import PAIR89
    from check88_cycle import SEED_READY
    assert __debug__ and final in ('install-cold','restore-cold')
    folder=HOME/'enhanced88rear89a'
    assert folder.resolve()==folder
    receipt=json.loads((folder/(final+'.json')).read_bytes())
    assert tuple(receipt['pair89'])==PAIR89 and receipt['kind']=='enhanced'
    assert receipt['seed']['pin']==SEED[1] and receipt['ready']==SEED_READY[1]
    assert 'synthetic_marker' not in receipt and 'continued_from' not in receipt
    js=[SEED,SEED_READY]
    for phase in ('install-applied','install-cold','restore-prepared','restore-applied','restore-cold'):
        p=folder/phase/'writes.bin'
        assert p.resolve()==p and p.is_file() and lab.file_hash(p)==receipt[phase]['pin']
        js.append((p,receipt[phase]['pin']))
        if phase==final:
            return js, receipt


def installed_delta89():
    from check89_minimal import AFTER,DEST
    raw=(DEST/'installed.json').read_bytes()
    assert __debug__ and sha256(raw).hexdigest()==AFTER
    return {k:bytes.fromhex(v) for k,v in json.loads(raw).items()}


def delta89(final):
    from check89_minimal import MANIFEST,AFTER,RUN,RESUMED,APPLIED
    assert __debug__ and final in ('install-cold','restore-cold') and RUN.resolve()==RUN
    assert RESUMED.resolve()==RESUMED and lab.file_hash(RUN/'install-applied.json')==APPLIED
    path=RESUMED/(final+'.json')
    assert path.resolve()==path
    receipt=json.loads(path.read_bytes())
    assert receipt['manifest']==MANIFEST and receipt['expected']==AFTER and receipt['physical'] is False
    assert receipt['seed']['pin']==SEED[1] and 'synthetic_marker' not in receipt
    assert receipt['install-applied']['pin']=='67f9f74cd65c41418f8227efbf611f1bf71c9ab2708272310c39c3017c5ef697'
    js=[SEED]
    for phase in ('install-prepared','install-applied','install-cold','restore-prepared','restore-applied','restore-cold'):
        folder=RUN if phase in ('install-prepared','install-applied') else RESUMED
        p=folder/phase/'writes.bin'
        assert p.resolve()==p and p.is_file()
        js.append((p,receipt[phase]['pin']))
        if phase==final:return js,receipt
    raise ValueError(final)


def installed_factory89(i=0,*,enhanced=False):
    from check89_factory_cycle import selection
    _,FOLDERS,PINS,_,_=selection(enhanced)
    assert __debug__ and i in (0,1)
    folder=FOLDERS[i]
    assert folder.resolve()==folder
    data=(folder/'installed.json').read_bytes()
    assert sha256(data).hexdigest()==PINS[i][1]
    return {k:bytes.fromhex(v) for k,v in json.loads(data).items()}


def factory89(final,*,enhanced=False):
    from check89_factory_cycle import selection
    WORK,_,PINS,_,_=selection(enhanced)
    phases=('install-prepared','install-applied','install-cold','restore-prepared','restore-applied','restore-cold')
    assert __debug__ and final in phases and WORK.resolve()==WORK
    restore=WORK
    if not enhanced and final.startswith('restore-'):
        from check89_stock_return import RETURN,COLD
        from check89_minimal import commands
        restore=RETURN
        assert restore.resolve()==restore and lab.file_hash(WORK/'install-cold.json')==COLD
        assert json.loads((restore/'consent.json').read_bytes())==commands(*selection(False)[1])
    path=restore/(final+'.json')
    assert path.resolve()==path
    receipt=json.loads(path.read_bytes())
    assert receipt['pair']==[list(p) for p in PINS] and receipt['physical'] is False
    assert receipt['seed']['pin']==SEED[1] and 'synthetic_marker' not in receipt
    from check89_factory_cycle import budget_for
    assert receipt['charged']==budget_for(enhanced)
    js=[SEED]
    for phase in phases:
        p=(WORK if phase.startswith('install-') else restore)/phase/'writes.bin'
        assert p.resolve()==p and p.is_file() and lab.file_hash(p)==receipt[phase]['pin']
        js.append((p,receipt[phase]['pin']))
        if phase==final:return js,receipt
    raise ValueError(final)


SELECTIVE={'factory89':False,'select89':True,'slim89':'compact','first89':'priority'}


def source(kind):
    if kind in SELECTIVE:return factory89('restore-cold',enhanced=SELECTIVE[kind])
    if kind=='delta89':return delta89('restore-cold')
    if kind=='rear89':
        return rear89('restore-cold')
    assert __debug__ and kind in PARTNERS
    base=HOME/(kind+'88normal89')
    assert base.resolve()==base
    receipt=json.loads((base/'restore-cold.json').read_bytes())
    js=paths(kind,'install-cold')
    assert receipt['kind']==kind and receipt['seed']['pin']==SEED[1]
    assert receipt['continued_from']=={p.parent.name:h for p,h in js[-2:]}
    assert 'synthetic_marker' not in receipt
    for phase in ('restore-prepared','restore-applied','restore-cold'):
        location=HOME/'enhanced88a' if kind=='enhanced' and phase=='restore-prepared' else base
        p=location/phase/'writes.bin'
        assert p.resolve()==p and p.is_file()
        js.append((p,receipt[phase]['pin']))
    assert len(js)==7
    return js,receipt


def report(kind):
    js,receipt=source(kind)
    ref={k:bytes.fromhex(v['sha256']) for k,v in baseline()['stock_app'].items()}
    prior,seed=observe([SEED],ref)
    # rear89 is the experimental tag. The original enhanced recovery contract
    # is bound by source() to the pinned PC pair and the real OEM journals.
    if kind in SELECTIVE:
        assert installed_factory89(1,enhanced=SELECTIVE[kind])==ref
        # Compare against the previous complete installed state, not a partial archive.
        partner='full119' if SELECTIVE[kind] else 'retain118'
    else:
        partner='retain118' if kind=='delta89' else PARTNERS[receipt['kind']]
    if kind=='rear89' and partner!='full119':
        raise ValueError('modified RBMedia requires full rollback')
    assert seed==receipt['seed'] and len(ref)==119 and ref==expected(partner)
    variants={'factory89':installed_factory89,'select89':installed89,'first89':installed89,'delta89':installed_delta89,'rear89':installed89}
    if kind=='slim89':
        from oasis89_delta import COMPACT
        candidate=installed89()|{TARGET:bytes.fromhex(COMPACT)}
        assert installed_factory89(enhanced='compact')==candidate
    else:
        candidate=variants[kind]() if kind in variants else expected(kind)
    if kind in ('select89','first89'):assert installed_factory89(enhanced=SELECTIVE[kind])==candidate
    assert len(candidate)==125
    result=dict(kind=kind,prefs=PREF,pins=[h for _,h in js],path='stock Type 2 / OEM menu / install / cold / OEM menu / restore / cold')
    for n,(side,phase) in enumerate([('install','prepared'),('install','applied'),('install','cold'),
                                     ('restore','prepared'),('restore','applied'),('restore','cold')],2):
        p=js[n-1][0].parent
        target=candidate if (n in (3,4,5)) else ref
        step=check_step(p,js[:n],target,prior,phase)
        key=side+'-'+phase
        if n>=5 or kind=='delta89' or kind in SELECTIVE or (kind=='rear89' and n>=3):
            assert all(receipt[key][k]==v for k,v in step.items())
        if phase=='applied':
            step['ram_B']=numeric(p,'progress.jsonl','guest_available_bytes')
        if phase=='cold':
            step['ramfs_B']=numeric(p,'root-store.jsonl','root_store_free_bytes')
        result[key]=step
        print(kind,key,step['app_count'],step['marker'],flush=True)
    with lab.hold(lab.STOCK,lab.MEDIA,js):
        final=snapshot(read_disk(js),'rollback',ref,candidate)
        assert final==receipt['restore-cold']['raw']==receipt['restore-applied']['raw']
        result.update(stock_volume=final['volume_sha256'],owned=final['owned'],
                      rb=final['resources'][TARGET],cold_png=lab.file_hash(js[-1][0].parent/'oem.png'))
    trace=js[-2][0].parent/'oem.mmc'
    result['tail']=analyze(js[:-1],lab.file_hash(trace))
    return result


if __name__=='__main__':
    for kind in sys.argv[1:]:
        proof=report(kind)
        blob=(json.dumps(proof,indent=2)+'\n').encode()
        dest=DOC/'oasis89'/('normal-'+kind+'.json')
        if dest.exists():
            assert dest.read_bytes()==blob
        else:
            with dest.open('xb') as f: f.write(blob)
        print(kind,sha256(blob).hexdigest(),proof['rb']['breaks'],len(proof['tail']['steps']))
