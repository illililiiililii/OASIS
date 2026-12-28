"""Closed PC-only delta installation from the untouched OEM update menu.
No install marker fixture, file deletion, package parameter or raw device I/O.
"""
from check88_cycle import (SEED, baseline, observe, lab, setup, hashes, app_files, load,
                           check_ini, verify_inventory, check_step, read_disk, snapshot,
                           LIMIT, FLOOR, review, directory, digest, PINS)
from oasis89_delta import DEST, HOME, verify, read, OEM, OFFICIAL, TARGET, CHANGES, OWNED
import json
import sys

MANIFEST='0014d9d2a85dd4a0aa8a8174c2650de6e63a27fdfa3a8dae20a089d2aeedce63'
AFTER='a1c1f81493f40ab5615073bd795a5a76d49e3f3c7281cb1b7b215d5aeee2731e'
SHORT=('5c6f6ffdf5f293f32e9d46c5c98ce6ad10d694d716ec341f6ee77b9fcc7ff549',
       'b9e45256d728a38af92652192ecf3342900aa2ed463c50339db9af1adc4c0396')
RUN=HOME/'base89deltaA'


def peak(original, written):
    if set(written)!=CHANGES|OWNED or len(original)!=119 or set(written)&set(original)!=CHANGES:
        raise ValueError('unexpected source or overwrite scope')
    manager='/application/ucomh_new.exe'
    occupancy=sum(original.values())+32+original[manager]
    high=occupancy
    for name,size in written.items():
        occupancy+=size-original.get(name,0)+1
        high=max(high,occupancy)
    if high>LIMIT-2-FLOOR:
        raise ValueError('original FAT budget exceeded',high)
    return high


def preflight(stock):
    lab.MANIFEST[DEST]=MANIFEST
    assert DEST.resolve()==DEST
    lab.verify_stage(DEST)
    folder=DEST/'USB/GD13MY'
    check_ini(folder/'install.ini',False)
    metadata={k:(folder/k).read_bytes() for k in ('install.ini','install.crc')}
    metadata['i30_2013.ver']=(folder.parent/'i30_2013.ver').read_bytes()
    verify_inventory(OEM,folder,metadata)
    pair=read(folder,SHORT)
    src=read(OEM/'GD13MY',OFFICIAL)
    raw=hashes(src)
    assert stock=={k:bytes.fromhex(v) for k,v in raw.items()}
    base=directory('base')/'installed.json'
    assert digest(base)==PINS['base'][1] and digest(DEST/'installed.json')==AFTER
    final=json.loads((DEST/'installed.json').read_bytes())
    verify(hashes(pair),final,raw,json.loads(base.read_bytes()))
    # Use check88_cycle.guard's in-order replacement accounting. Additionally
    # reserve the *entire* previous manager until the end of the installation.
    # oasis27_trace still interlocks each write against both FAT copies.
    blocks=lambda src:{n.casefold():(len(b)+511)//512 for n,b in app_files(*src)}
    limit=peak(blocks(src),blocks(pair))
    assert review('retain118')==stock
    return {k:bytes.fromhex(v) for k,v in final.items()},limit


def run():
    if not __debug__ or RUN.resolve()!=RUN or RUN.exists() or lab.disk_usage(HOME).free<=14<<30:
        raise ValueError('fresh private workspace required')
    setup()
    assert lab.file_hash(lab.REPLAY)=='02df2976336c6019bb46613fa91637b9f1224192607d85f1124c4df1e4c8a38c'
    ref=baseline()['stock_app']
    stock={k:bytes.fromhex(v['sha256']) for k,v in ref.items()}
    js=[SEED]
    prior,seed=observe(js,stock)
    target,limit=preflight(stock)
    result=dict(seed=seed,manifest=MANIFEST,expected=AFTER,charged=limit,physical=False)
    print('verified original, delta and recovery',len(stock),len(target),limit,flush=True)
    lab.RUN=RUN
    RUN.mkdir()
    # .061 button Y was restored. Keep every other command and its timestamp.
    old=lab.RESTORE_UI
    playback=json.loads(old.read_bytes())
    cmd=playback['ui_commands'][0]['command']
    assert cmd==['tap','400','390']
    cmd[2]='420'
    replay=RUN/'consent.json'
    replay.write_text(json.dumps(playback,indent=2))
    for side,root,before,after in [('install',DEST,stock,target),
                                   ('restore',directory('retain118'),target,stock)]:
        for stage in ('prepared','applied','cold'):
            name=side+'-'+stage
            assert lab.disk_usage(HOME).free>10<<30
            # Both cold screens must match a *whole*, pinned stock reference.
            # This flag only selects the PNG when there is no stage and no USB.
            if side=='restore' and stage=='prepared':
                assert json.loads(replay.read_bytes())==playback
                lab.RESTORE_UI=replay
            try:
                lab.phase(name,js,None if stage=='cold' else stage,root,
                          restore=side=='restore' or stage=='cold')
            finally:
                lab.RESTORE_UI=old
            expected=before if stage=='prepared' else after
            info=check_step(RUN/name,js,expected,prior,stage)
            if stage!='prepared':
                with lab.hold(lab.STOCK,lab.MEDIA,js):
                    info['raw']=snapshot(read_disk(js),'apply' if side=='install' else 'rollback',stock,target)
                assert info['raw']['members']==len(after)
            result[name]=info
            with (RUN/(name+'.json')).open('x') as f:json.dump(result,f,indent=2)
            print('verified',name,len(expected),info['pin'],flush=True)


if __name__=='__main__':
    if len(sys.argv)!=1:raise ValueError('no device or output path')
    run()
