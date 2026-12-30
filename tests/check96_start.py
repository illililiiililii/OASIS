"""First complete guidance block on an unused four-header serial device."""
from hashlib import sha256
import json
from pathlib import Path

from check95_ring import AudioPreemption,FIELDS,HOLDS,WAKES,options

BASE='647e48ce21044f5306abf34585d89ed9b67edb132f9f0ae4edc0ed0aabd2bd91'
FLAGS=(*options(True),'-DOASIS_RING95','-DOASIS_START96')


def trial(arm,wake,*settings):
    return arm.run_arm('ce_flow94.c',*FLAGS,*settings,f'-DWAKE94={wake}','-DTRACE95')


def validate(raw,wake,hold):
    r=dict(zip(FIELDS,raw[:15],strict=True))
    assert len(raw)==31 and r['peak']==8 and not r['sample_errors']
    assert 1<=r['per_poll']<=2 and 1<=r['max_calls']<=21
    assert r['max_ms']<=84+wake-4 and r['wait_ms']%wake==0
    wall,now,due,used,depth,writes,cursor,end=raw[15:23]
    flags=raw[23:27]
    ends=raw[27:31]
    assert wall==500+now and used==3840 and depth==8 and writes>=11 and due>0
    assert cursor==writes%4 and max(ends)==end
    assert all(flag==(18 if done>wall else 3) for flag,done in zip(flags,ends,strict=True))
    # The serial hold must delay all successors. Do not remove the hold
    # or mark a submitted header as ready to admit another packet.
    assert end>=500+writes*20+hold
    assert all(ends[(cursor+i)%4]==end-60+i*20 for i in range(4))
    if r['accepted']==40:
        assert (r['credits'],r['blocks'],r['remaining'])==(40,128,0)
    else:
        assert r['accepted']-r['credits']==8 and r['remaining']==16384 and r['blocks']<128
    return dict(**r,first_pressure=list(raw[15:]))


def baseline():
    source=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis90/ring95.json'
    raw=source.read_bytes().replace(b'\r\n',b'\n')
    assert sha256(raw).hexdigest()==BASE
    before=json.loads(raw)
    assert [(row['wake_ms'],row['delay_ms']) for row in before['results']]==[(w,h) for w in WAKES for h in HOLDS]
    return before


def report(progress=False,*,ahead=False):
    if not __debug__:
        raise ValueError('checks required')
    arm=AudioPreemption()
    before=baseline()
    extra=['-DOASIS_AHEAD96'] if ahead else []
    arm.run_arm('ce_flow94.c',*FLAGS,*extra,'-DGUARDS94')
    cases=[]
    for row in before['results']:
        wake,hold=row['wake_ms'],row['delay_ms']
        record=trial(arm,wake,*extra,'-DHOLD95='+str(hold))
        case=dict(wake_ms=wake,hold_ms=hold,ring95=row['ring95'],first96=validate(record,wake,hold))
        cases.append(case)
        if progress:
            print('first96',wake,hold,*record[:3],flush=True)
    return dict(synthetic=True,ahead=ahead,baseline_sha256=BASE,conditions={k:v for k,v in before.items() if k!='results'},
                complete={k:sum(x[k]['accepted']==40 for x in cases) for k in ('ring95','first96')},
                trials=cases)


if __name__=='__main__':
    import sys
    assert sys.argv[1:] in ([],['ahead'])
    print(json.dumps(report(True,ahead=bool(sys.argv[1:])),allow_nan=False))
