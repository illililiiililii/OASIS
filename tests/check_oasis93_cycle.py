"""One checked private side-resource cycle. Only continue at a verified receipt boundary."""
import json
import sys
from check_oasis93_stage import create, HOME
from check_a011_cycle import (lab, SEED, setup, selection, commands, observe, ORDER, replay_steps,
                              validate, EXISTING)


def run(start, stop, cycle='cycle1'):
    if cycle=='r17p':
        from check_oasis96_stage import DEST as UP,RUN,checked_pair as readback,VERSION
        from check_oasis95_stage import BACK
        if stop not in ORDER[:3]:
            raise ValueError('R17P installation only')
        cycle='cycle1'
    elif cycle in ('r17','r17-repeat'):
        from check_oasis95_stage import UP,BACK,RUN,readback,VERSION
        cycle='cycle2' if cycle=='r17-repeat' else 'cycle1'
    elif cycle=='r16':
        from check_oasis94_stage import UP,BACK,RUN,readback,VERSION
        cycle='cycle1'
    else:
        from check_oasis93_stage import UP,BACK,RUN,readback,VERSION
    if cycle not in ('cycle1','cycle2'):
        raise ValueError('R15 supports exactly two verified passes')
    dest=HOME/f'{VERSION}-enhanced-{cycle}'
    if (not __debug__ or start not in ORDER or stop not in ORDER or ORDER.index(start)>ORDER.index(stop)
            or dest.resolve()!=dest or dest.exists()!=(start!=ORDER[0]) or EXISTING.resolve()!=EXISTING
            or not EXISTING.is_dir() or lab.disk_usage(HOME).free<(16<<30)+(300<<20)):
        raise ValueError('fixed local PC test and receipt boundary required')
    setup()
    assert lab.file_hash(lab.REPLAY)=='02df2976336c6019bb46613fa91637b9f1224192607d85f1124c4df1e4c8a38c'
    stock,target,item=readback()
    for root,key in [(UP,'pins'),(BACK,'rollback_pins')]:
        lab.MANIFEST[root]=item[key][0]
    stock,target=({k:bytes.fromhex(d) for k,d in files.items()} for files in (stock,target))
    playback=commands(*selection(True)[1])
    js=[SEED]
    prior,seed=observe(js,stock)
    assert seed['settings']==18 and seed['marker'] is None
    report=dict(version=VERSION,profile='enhanced',physical=False,seed=seed,
                pins=item['pins'],rollback_pins=item['rollback_pins'])
    if cycle=='cycle2':
        from check_a011_cycle import first_return
        if VERSION=='A011-R17':
            from check_oasis95_return import COLD, require_first
            require_first()
        else:
            from check_oasis93_completion import COLD
        proof=first_return(RUN,playback,js,report.copy(),stock,target,prior)
        assert proof['receipt']==COLD
        report['first_return']=proof
    replay=dest/'consent.json'
    if start==ORDER[0]:
        create(dest)
        with replay.open('x') as out:
            json.dump(playback,out,indent=2)
    assert replay.resolve(strict=True)==replay and json.loads(replay.read_bytes())==playback
    replay_steps(dest,ORDER[:ORDER.index(start)],js,report,stock,target,prior)
    lab.RUN=dest
    for action in ORDER[ORDER.index(start):ORDER.index(stop)+1]:
        assert lab.disk_usage(HOME).free>(16<<30)+(250<<20)
        receipt=dest/(action+'.json')
        assert not receipt.exists() and not (dest/action).exists()
        side,step=action.split('-')
        restore=side=='restore'
        old=lab.RESTORE_UI
        if restore:
            lab.RESTORE_UI=replay
        try:
            lab.phase(action,js,None if step=='cold' else step,BACK if restore else UP,restore=restore)
        finally:
            lab.RESTORE_UI=old
        row=report[action]=validate(dest,action,js,stock,target,prior)
        if step!='prepared':
            assert row['media']['runs']==[[14812,152767]]
        with receipt.open('x',encoding='utf8') as out:
            json.dump(report,out,indent=2)
        print('Checked',VERSION,action,row['pin'],flush=True)


if __name__=='__main__':
    run(*sys.argv[1:])
