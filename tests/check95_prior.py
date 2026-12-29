"""Check delayed wakes when WaveOut was busy *before* guidance dispatch. Offline."""
import json

from check95_prime import AudioPreemption,FIELDS,options


def report():
    if not __debug__:
        raise ValueError('checks required')
    arm=AudioPreemption()
    results=[]
    for prior,wake in ((1,48),(1,64),(2,48),(2,64),(3,48),(3,64),(2,32),(3,32),(4,32)):
        row=dict(rejections=prior,wake_ms=wake)
        for mode,key in enumerate(('ready','prime')):
            data=arm.run_arm('ce_flow94.c',*options(mode),f'-DPRIOR95={prior}',
                             f'-DWAKE94={wake}','-DTRACE95')
            assert data[15:]==(0,)*16
            r=row[key]=dict(zip(FIELDS,data[:15],strict=True))
            assert r['peak']==8 and not r['sample_errors'] and not r['driver_full']
            assert r['max_ms']<=84+wake-4 and not r['wait_ms']%wake
            assert 1<=r['per_poll']<=2 and 1<=r['max_calls']<=21
            if r['accepted']==40:
                assert data[1:3]==(40,128) and not r['remaining']
            else:
                assert data[:6]==(12,4,14,8,1,16384)
        expected=40 if prior<=(84+wake-1)//wake else 12
        assert row['ready']['accepted']==row['prime']['accepted']==expected
        results.append(row)
    return dict(synthetic=True,results=results)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
