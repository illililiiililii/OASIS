"""Full FAT / RB / DiskA2 / DiskA3 replay including all six prior journals on a repeat."""
import json
from check_a011_cycle import HOME,SEED,ORDER,lab,observe,selection,commands,first_return,replay_steps
from check_a011_user_data import audit_volumes
from check_oasis93_retention import transaction,FIRST,COUNT
from check_oasis93_completion import COLD
from check_oasis93_side import TARGET


def audit(version,side, *, repeat17=False):
    if not __debug__ or side not in ('install','restore') or version not in ('R15','R16','R17'):
        raise ValueError('named cold receipt required')
    if repeat17 and version!='R17':raise ValueError('R17 only')
    if version=='R17':
        from check_oasis95_stage import RUN,UP,readback
        root,cycle=RUN,'cycle1'
        if repeat17:
            from check_oasis95_return import require_first
            require_first()
            root,cycle=HOME/'A011-R17-enhanced-cycle2','cycle2'
    elif version=='R16':
        from check_oasis94_stage import RUN,UP,readback
        root,cycle=RUN,'cycle1'
    else:
        from check_oasis93_stage import RUN,UP,readback
        root,cycle=HOME/'A011-R15-enhanced-cycle2','cycle2'
    end=side+'-cold'
    path=root/(end+'.json')
    if path.resolve(strict=True)!=path:raise ValueError('unsafe path')
    pin=lab.file_hash(path)
    stock,target,receipt=readback()
    assert target[TARGET]==stock[TARGET] and lab.file_hash(UP/'installed.json')==receipt['pins'][1]
    installed_map=target
    stock,target=({p:bytes.fromhex(x) for p,x in data.items()} for data in (stock,target))
    history={k:receipt[k] for k in ('version','profile','physical','pins','rollback_pins')}
    js=[SEED]
    prior,history['seed']=observe(js,stock)
    playback=commands(*selection(True)[1])
    assert json.loads((root/'consent.json').read_bytes())==playback
    sequence=[('seed',None)]
    if cycle=='cycle2':
        first=history.copy()
        history['first_return']=first_return(RUN,playback,js,first,stock,target,prior)
        expected=COLD
        if repeat17:
            from check_oasis95_return import COLD as expected
        assert history['first_return']['receipt']==expected
        sequence.extend(('previous-'+k,first[k]) for k in ORDER)
    stages=ORDER[:ORDER.index(end)+1]
    offset=len(js)
    replay_steps(root,stages,js,history,stock,target,prior)
    assert len(js)==len(sequence)+len(stages)
    rows={}
    for i,phase in enumerate(stages,offset):
        value=history[phase]
        sequence.append((phase,value))
        if phase.endswith('applied'):
            rows[phase]=transaction(root/phase,js[:i],value,installed_map)
        if phase.endswith('cold'):
            assert value['media']['runs']==[[FIRST,COUNT]]
            assert value['raw']==history[phase.replace('cold','applied')]['raw']
            assert value['cold_menu'] and value['marker'] is None
            rows[phase]=dict(files=value['app_count'],owned=value['raw']['owned'],
                             after_menu=value['completion']['later_writes'],
                             image=lab.file_hash(root/phase/'oem.png'))
    rep=lab.file_hash(root/'install-cold.json') if cycle=='cycle2' else None
    settings=audit_volumes(root,js,sequence,history['version'],side,pin,cycle,
                           history.get('first_return'),rep)
    assert lab.file_hash(path)==pin and json.loads(path.read_bytes())==history
    return dict(data=settings,transactions=rows,physical=False,release=False,
                independent_recovery_proven=False,power_off_permission=False)


if __name__=='__main__':
    import sys
    print(json.dumps(audit(*sys.argv[1:]),indent=2))
