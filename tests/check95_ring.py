"""Compare a single late serial WaveOut completion under USB pressure. PC ARM only."""
import json
from check95_prime import AudioPreemption, FIELDS, options

WAKES=(48,32,64,4,16)
HOLDS=(80,60,100,120,140,40)


def trial(arm,wake,hold,candidate):
    extra=['-DOASIS_RING95'] if candidate else []
    return arm.run_arm('ce_flow94.c',*options(True),*extra,f'-DHOLD95={hold}',
                       f'-DWAKE94={wake}','-DTRACE95')


def check(data,wake,hold):
    # At the first saturated read, the four prepared headers are queued.
    # Only the endpoint's actual completion times move with the delay.
    assert data[15:]==(788,288,300,3840,8,14,2,812+hold,18,18,18,18,
                       792+hold,812+hold,752+hold,772+hold)
    r=dict(zip(FIELDS,data[:15],strict=True))
    assert r['peak']==8 and not r['sample_errors']
    assert 1<=r['per_poll']<=2 and 1<=r['max_calls']<=21
    assert r['max_ms']<=84+wake-4 and r['wait_ms']%wake==0
    if r['accepted']==40:
        assert data[1:3]==(40,128) and not r['remaining']
    else:
        assert r['accepted']-r['credits']==8 and r['remaining']==16384
        assert r['blocks']<128
    return r


def compare(read):
    if not __debug__:
        raise ValueError('checks required')
    rows=[]
    for wake in WAKES:
        for hold in HOLDS:
            row=dict(wake_ms=wake,delay_ms=hold)
            for mode in ('prime','ring95'):
                data=read(wake,hold,mode)
                row[mode]=check(data,wake,hold)
            rows.append(row)
    assert rows[0]['prime']['accepted']==13 and rows[0]['ring95']['accepted']==40
    return dict(synthetic=True,input_period_ms=24,hold_at_block=11,capacity=8,
                packets=40,mono_samples=40960,results=rows)


def report():
    arm=AudioPreemption()
    return compare(lambda wake,hold,mode:trial(arm,wake,hold,mode=='ring95'))


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
