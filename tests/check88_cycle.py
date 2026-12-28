"""OEM PC-only APP cycles. Start from the exact Type 2 .061 handoff before apply."""
from pathlib import Path
import json
import sys
from check87_cycle import setup, SEED, observe, baseline, lab, PREF
from check87_audit import check_step
from gates46_return import read_disk
from av9_inventory import snapshot
from oasis88_package import HOME, PROFILES, directory, digest, check_ini, hashes, load, TARGET
from oasis29_interlock import LIMIT, FLOOR
from build_gd13my_app_archive import app_files
from build_gd13my_bench_metadata import verify_inventory

SEED_READY=(lab.WORK/'astra87/cycle87a/install-prepared/writes.bin',
            '6686808730bc8459f99a56f721c28f6114cc99b96d8aab642342be8a129987ce')
from oasis88_package import PARTNERS, PINS


def local_pair(kind,rear89):
    if not rear89:
        return directory(kind),PINS[kind]
    from oasis88_package import rear89_root
    from oasis89_hot import PAIR89
    if kind!='enhanced':
        raise ValueError('incorrect rear trial pair')
    return rear89_root(),PAIR89


def review(kind,*,rear89=False):
    root,(m,p)=local_pair(kind,rear89)
    lab.MANIFEST[root]=m
    lab.verify_stage(root)
    assert digest(root/'installed.json')==p
    expected={k:bytes.fromhex(v) for k,v in json.loads((root/'installed.json').read_bytes()).items()}
    folder=root/'USB/GD13MY'
    check_ini(folder/'install.ini', kind in PARTNERS.values())
    metadata={k:(folder/k).read_bytes() for k in ('install.ini','install.crc')}
    metadata['i30_2013.ver']=(folder.parent/'i30_2013.ver').read_bytes()
    verify_inventory(lab.OEM,folder,metadata)
    files=dict(app_files(*load(folder)))
    actual=hashes(load(folder))
    if kind in ('base','retain118'):
        assert TARGET not in actual
        actual[TARGET]=baseline()['stock_app'][TARGET]['sha256']
    assert {k:bytes.fromhex(v) for k,v in actual.items()}==expected
    return expected


def guard(before,kind,*,rear89=False):
    sizes=lambda b:(len(b)+511)//512
    old={k.casefold():sizes(b) for k,b in before.items()}
    root,_=local_pair(kind,rear89)
    charged=sum(old.values())+32
    peak=charged
    for k,b in app_files(*load(root/'USB/GD13MY')):
        charged+=sizes(b)-old.get(k.casefold(),0)+1
        peak=max(peak,charged)
    if peak>LIMIT-2-FLOOR:
        raise ValueError('virtual admission would exceed budget before delete stage',peak)
    return peak


def cold_checkpoint(kind,prior,expected):
    # Never accept arbitrary logs or the synthetic marker from check88_return.
    from oasis88_field import CYCLE_HASH, DOC
    from check88_live import paths
    proof=DOC/'oasis88/cycle88.json'
    assert digest(proof)==CYCLE_HASH
    job=json.loads(proof.read_bytes())[kind+'_install']
    chain=paths(kind,'install-cold')
    assert chain[:2]==[SEED,SEED_READY] and len(chain)==4
    assert job['source']==chain[-1][0].parent.parent.name
    for phase,js in [('applied',chain[:3]),('cold',chain)]:
        assert js[-1][1]==job[phase]['pin']
        actual=check_step(js[-1][0].parent,js,expected,prior,phase)
        assert all(job[phase][key]==value for key,value in actual.items())
    return chain


def prepared_checkpoint(chain,prior,expected,pin):
    # No synthetic fixture, missing sectors or caller-selected paths.
    source=chain[-1][0].parent.parent
    assert source==HOME/'enhanced88a' and chain[-1][0].parent.name=='install-cold'
    assert len(pin)==64 and all(c in '0123456789abcdef' for c in pin)
    phase=source/'restore-prepared'
    journal=phase/'writes.bin'
    assert phase.resolve()==phase and journal.resolve()==journal
    previous=json.loads((source/'restore-prepared.json').read_bytes())
    assert previous['kind']=='enhanced' and previous['restore-prepared']['pin']==pin
    assert previous['install-cold']['pin']==chain[-1][1]
    assert previous['install-applied']['pin']==chain[-2][1]
    js=chain+[(journal,pin)]
    verified=check_step(phase,js,expected,prior,'prepared')
    assert verified==previous['restore-prepared'] and verified['marker']=='01'
    return js,verified


def run(kind,tag,mode='full',prepared_pin=None):
    if not __debug__ or kind not in PARTNERS or not tag.startswith(kind+'88') or not tag.isalnum():
        raise ValueError('fresh local A010 trial required')
    assert mode in ('full','boot','from-cold','from-prepared','rear89')
    rear89=mode=='rear89'
    if rear89:
        assert kind=='enhanced' and tag.startswith('enhanced88rear89')
    else:
        assert not tag.startswith('enhanced88rear89')
    assert (mode=='from-prepared')==(prepared_pin is not None)
    if prepared_pin is not None:
        assert kind=='enhanced'
    lab.RUN=HOME/tag
    assert lab.RUN.resolve()==lab.RUN
    lab.RUN.mkdir()
    setup()
    ref=baseline()['stock_app']
    stock={k:bytes.fromhex(v['sha256']) for k,v in ref.items()}
    js=[SEED,SEED_READY]
    prior,seed=observe(js[:1],stock)
    observe(js,stock,True)
    expected=review(kind,rear89=rear89)
    src=dict(app_files(*load(lab.OEM/'GD13MY')))
    summary=dict(kind=kind,seed=seed,ready=SEED_READY[1],estimated_peak_clusters=guard(src,kind,rear89=rear89))
    if rear89:
        summary['pair89']=local_pair(kind,True)[1]
    print('preflight passed',summary,flush=True)
    def stage(side,step):
        label=side+'-'+step
        restore=side=='restore'
        root=directory(PARTNERS[kind]) if restore else local_pair(kind,rear89)[0]
        tgt=stock if restore and step!='prepared' else expected
        lab.phase(label,js,None if step=='cold' else step,root,restore=restore)
        info=check_step(lab.RUN/label,js,tgt,prior,step)
        if step!='prepared':
            with lab.hold(lab.STOCK,lab.MEDIA,js):
                snap=snapshot(read_disk(js),'rollback' if restore else 'apply',stock,expected)
            info['raw']=snap
        summary[label]=info
        (lab.RUN/(label+'.json')).write_text(json.dumps(summary,indent=2))
        print('verified',label,len(tgt),info['pin'],flush=True)
    if mode in ('from-cold','from-prepared'):
        js=cold_checkpoint(kind,prior,expected)
        summary['continued_from']={path.parent.name:pin for path,pin in js[-2:]}
        print('verified existing PC install before rollback',flush=True)
    else:
        stage('install','applied')
        stage('install','cold')
        if mode=='boot':
            return
    assert review(PARTNERS[kind])==stock
    if mode=='from-prepared':
        js,summary['restore-prepared']=prepared_checkpoint(js,prior,expected,prepared_pin)
    else:
        stage('restore','prepared')
    stage('restore','applied')
    stage('restore','cold')


if __name__=='__main__':
    run(*sys.argv[1:])
