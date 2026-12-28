"""Run only the stock-layout restore from the sealed factory89 cold boot."""
from check89_cycle import factory89
from check89_factory_cycle import WORK,HOME,FOLDERS,members,check
from check89_minimal import (commands,execute,setup,lab,json,sys,baseline,observe,SEED,
                            digest,check_step,snapshot,read_disk)

RETURN=HOME/'base89factoryUI'
COLD='ff8d472a9d0d2c6f04dfd5034a8da4be7635b80b54cfb57f6624126642ee00ea'


def run():
    if (not __debug__ or sys.argv[1:] or RETURN.resolve()!=RETURN or RETURN.exists()
            or lab.disk_usage(HOME).free<=14<<30):
        raise ValueError('new private directory required')
    setup()
    assert digest(WORK/'install-cold.json')==COLD
    js,result=factory89('install-cold')
    assert len(js)==4 and js[0]==SEED
    patch,full,_=members(0)
    rollback,original,_=members(1)
    check(original,full,patch,rollback)
    target={k:bytes.fromhex(v) for k,v in full.items()}
    stock={k:bytes.fromhex(v['sha256']) for k,v in baseline()['stock_app'].items()}
    assert stock=={k:bytes.fromhex(v) for k,v in original.items()}
    prior,seed=observe([SEED],stock)
    assert result['seed']==seed
    with lab.hold(lab.STOCK,lab.MEDIA,js):
        step=check_step(WORK/'install-cold',js,target,prior,'cold')
        step['raw']=snapshot(read_disk(js),'apply',stock,target)
        assert result['install-cold']==json.loads(json.dumps(step))
    playback=commands(*FOLDERS)
    stale=commands(*FOLDERS,historical=True)
    assert json.loads((WORK/'consent.json').read_bytes())==stale
    assert [n for n,(a,b) in enumerate(zip(playback['ui_commands'],stale['ui_commands'])) if a!=b]==[4,5,6]
    RETURN.mkdir()
    lab.RUN=RETURN
    with (RETURN/'consent.json').open('x') as f:json.dump(playback,f,indent=2)
    execute(RETURN,js,prior,stock,target,result,*FOLDERS,playback,True)


if __name__=='__main__':run()
