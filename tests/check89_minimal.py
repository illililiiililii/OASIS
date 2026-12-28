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
RESUMED=HOME/'base89deltaB'
APPLIED='cb55a7845aff19137164f1d060ec2e6ad08cd884bd02d4efa557abb2c8710215'


def peak(original, written):
    if set(written)!=CHANGES|OWNED or len(original)!=119 or set(written)&set(original)!=CHANGES:
        raise ValueError('unexpected source or overwrite scope')
    return charge(original,written)


def charge(original,written):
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


def resume(prior,stock,target,base):
    path=RUN/'install-applied.json'
    if RUN.resolve()!=RUN or path.resolve()!=path or digest(path)!=APPLIED:
        raise ValueError('wrong install receipt')
    receipt=json.loads(path.read_bytes())
    assert receipt==base|{k:receipt[k] for k in ('install-prepared','install-applied')}
    js=[SEED]
    for phase in ('prepared','applied'):
        label='install-'+phase
        step=receipt[label]
        p=RUN/label/'writes.bin'
        assert p.resolve()==p and p.is_file()
        js.append((p,step['pin']))
        verify=check_step(p.parent,js,target if phase=='applied' else stock,prior,phase)
        if phase=='applied':
            assert digest(p.parent/'oem.mmc')=='a71417129ef939087ab82cad91ec33f95527b3af9962dfe3e000d4422b73db80'
            with lab.hold(lab.STOCK,lab.MEDIA,js):
                verify['raw']=snapshot(read_disk(js),'apply',stock,target)
        assert verify==step
    return js,receipt


def run(continued=False):
    work=RESUMED if continued else RUN
    if not __debug__ or work.resolve()!=work or work.exists() or lab.disk_usage(HOME).free<=14<<30:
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
    if continued:
        js,result=resume(prior,stock,target,result)
        print('reopened frozen OEM installation',js[-1][1],flush=True)
    phases(work,js,prior,stock,target,result,DEST,directory('retain118'),continued)


def commands(install,restore,continued=False,*,historical=False):
    old=lab.RESTORE_UI
    assert lab.file_hash(old)=='9ea90acc2516045740071487acda4f0ddc8c6a5b469861d81bf96c3c49632ad9'
    playback=json.loads(old.read_bytes())
    cmd=playback['ui_commands'][0]['command']
    assert cmd==['tap','400','390']
    if install in (HOME/'A010-select18pc-PC-HOLD',HOME/'A010-compact18pc-PC-HOLD',HOME/'A010-first18pc-PC-HOLD'):
        assert restore==HOME/'A010-select12pc-PC-HOLD' and not continued
        # This candidate retains the enhanced consent artwork at y=390.
    else:
        cmd[2]='420'
    if install==HOME/'A010-factory12pc-PC-HOLD' and not historical:
        assert restore==HOME/'A010-factory6pc-PC-HOLD'
        assert lab.file_hash(lab.REPLAY)=='02df2976336c6019bb46613fa91637b9f1224192607d85f1124c4df1e4c8a38c'
        base=json.loads(lab.REPLAY.read_bytes())['ui_commands']
        actions=playback['ui_commands']
        assert len(actions)==8 and len(base)==7
        # Retain all CE times and the MENU sequence. Only the three tap
        # targets after MENU differ on the restored stock layout.
        for src,dst in zip(base[-4:],actions[-4:]):
            assert src['command'][0]==dst['command'][0]=='tap'
            dst['command']=src['command']
    return playback


def phases(work,js,prior,stock,target,result,install,restore,continued=False,*,reopen=False):
    assert __debug__ and work.resolve()==work and work.exists()==reopen and lab.disk_usage(HOME).free>14<<30
    lab.RUN=work
    if not reopen:work.mkdir()
    playback=commands(install,restore,continued,historical=reopen)
    replay=work/'consent.json'
    if reopen:
        from check89_reopen import cold
        assert not continued and json.loads(replay.read_bytes())==playback
        cold(work,js,prior,stock,target,result)
    else:
        replay.write_text(json.dumps(playback,indent=2))
    execute(work,js,prior,stock,target,result,install,restore,playback,reopen,continued)


def execute(work,js,prior,stock,target,result,install,restore,playback,reopen,continued=False):
    replay=work/'consent.json'
    old=lab.RESTORE_UI
    for side,root,before,after in [('install',install,stock,target),
                                   ('restore',restore,target,stock)]:
        for stage in ('prepared','applied','cold'):
            name=side+'-'+stage
            assert lab.disk_usage(HOME).free>10<<30
            if side=='install' and (reopen or (continued and stage!='cold')):
                continue
            # The warning screen is stock on both boots. Menu after consent
            # still has the AA button until rollback. Require the complete
            # pinned candidate menu on install, stock on rollback.
            if side=='restore' and stage=='prepared':
                assert json.loads(replay.read_bytes())==playback
                lab.RESTORE_UI=replay
            try:
                lab.phase(name,js,None if stage=='cold' else stage,root,
                          restore=side=='restore')
            finally:
                lab.RESTORE_UI=old
            expected=before if stage=='prepared' else after
            info=check_step(work/name,js,expected,prior,stage)
            if stage!='prepared':
                with lab.hold(lab.STOCK,lab.MEDIA,js):
                    info['raw']=snapshot(read_disk(js),'apply' if side=='install' else 'rollback',stock,target)
                assert info['raw']['members']==len(after)
            result[name]=info
            with (work/(name+'.json')).open('x') as f:json.dump(result,f,indent=2)
            print('verified',name,len(expected),info['pin'],flush=True)


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--from-applied']):raise ValueError('no device or output path')
    run(bool(sys.argv[1:]))
