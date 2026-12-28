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


def source(kind):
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
    assert seed==receipt['seed'] and len(ref)==119 and ref==expected(PARTNERS[kind])
    candidate=expected(kind)
    assert len(candidate)==125
    result=dict(kind=kind,prefs=PREF,pins=[h for _,h in js],path='stock Type 2 / OEM menu / install / cold / OEM menu / restore / cold')
    for n,(side,phase) in enumerate([('install','prepared'),('install','applied'),('install','cold'),
                                     ('restore','prepared'),('restore','applied'),('restore','cold')],2):
        p=js[n-1][0].parent
        target=candidate if (n in (3,4,5)) else ref
        step=check_step(p,js[:n],target,prior,phase)
        key=side+'-'+phase
        if n>=5:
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
