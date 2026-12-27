"""Run the pinned .061 installer from a changed Type 2 user profile, virtual journals only."""
from contextlib import ExitStack
from hashlib import sha256
import json
import sys

from gates46_return import setup, STEPS, lab, baseline, FOLLOW_DEST, FOLLOW_PINS
from gates46_resume import AppPartitionOverlay, mount, read_files, read_sectors
from oasis40_cycle import verify, FOLLOW_MANIFEST

SEED=(lab.WORK/'astra62/stock86after/cow.bin','de5b583dc2cc1fa6b80f757f3d1adc9c749de30e77ce5fbcadc93246eb588f7a')
PREF='648b5f31e5b24faecf34a01d6cc421fe52458daefbf903afeeedf7befb69be01'
HOME=lab.WORK/'astra87'


def observe(journals, expected, prepared=False):
    with ExitStack() as stack:
        stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,journals))
        image=AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                  stack.enter_context(lab.STOCK.open('rb')))
        parts,sectors=read_sectors(image,journals)
        if len(journals)==1:
            lo,hi=parts[2]['lba']
            assert len(sectors)==3067 and all(lo<=lba<=hi for lba in sectors)
        with mount(image,parts,sectors,2) as fs:
            cfg=read_files(fs)
        with mount(image,parts,sectors,0) as fs:
            files=read_files(fs)
            marker=fs.readbytes('/install.a').hex() if '/install.a' in files else None
            if prepared:
                assert marker=='01'
                del files['/install.a']
            else:
                assert marker is None
        assert cfg['/navi/bkuphcs'].hex()==PREF
        assert files==expected
        return cfg,dict(entries=len(files),marker=marker,type2=True,settings=len(cfg),pin=journals[-1][1])


def cycle(tag):
    if not __debug__ or not tag.startswith('cycle87') or not tag.isascii() or not tag.isalnum():
        raise RuntimeError('fresh PC-only run tag required')
    lab.RUN=HOME/tag
    assert lab.RUN.resolve()==lab.RUN and not lab.RUN.exists()
    setup()
    assert lab.file_hash(lab.REPLAY)=='02df2976336c6019bb46613fa91637b9f1224192607d85f1124c4df1e4c8a38c'
    lab.MANIFEST[FOLLOW_DEST]=FOLLOW_MANIFEST
    lab.verify_stage(FOLLOW_DEST)
    lab.verify_stage(lab.BACK)
    verify(True,a009=True)
    inventory=baseline()
    stock,app=[{p:bytes.fromhex(info['sha256']) for p,info in inventory[key].items()}
               for key in ('stock_app','a009_app')]
    assert len(stock)==119 and len(app)==123
    lab.RUN.mkdir()
    js=[SEED]
    results={}
    cfg,results['seed']=observe(js,stock)
    with lab.bind(FOLLOW_DEST,FOLLOW_MANIFEST):
        lab.inspect([],candidate=FOLLOW_DEST/'USB/GD13MY',archive_pins=FOLLOW_PINS)
    before=stock
    for name,root,after in [('install',FOLLOW_DEST,app),('restore',lab.BACK,stock)]:
        for step in STEPS:
            key=name+'-'+step
            lab.phase(key,js,None if step=='cold' else step,root)
            prepared=step=='prepared'
            data,info=observe(js,before if prepared else after,prepared)
            info['changed_setting_files']=sorted(p for p in set(cfg)|set(data) if data.get(p)!=cfg.get(p))
            assert all(p.startswith('/') for p in info['changed_setting_files'])
            if not prepared:
                snap=lab.inspect(js,name=='restore',candidate=FOLLOW_DEST/'USB/GD13MY',archive_pins=FOLLOW_PINS)
                assert snap['members']==len(after)
            results[key]=info
            (lab.RUN/'visit.json').write_text(json.dumps(results,indent=2))
            print('passed',key,info,flush=True)
        lab.verify_stage(root)
        before=after


if __name__=='__main__':
    cycle(*sys.argv[1:])
