"""Check a serial four-header sink under full-queue backpressure. Offline ARM only."""
import json

from test_ce_audio_preemption import AudioPreemption

FIELDS=('accepted','credits','blocks','peak','per_poll','remaining','elapsed_ms',
        'sample_errors','driver_full','wait_calls','wait_ms','max_ms','lag_ms',
        'immediate','max_calls')
START=(788,288,300,3840,8,14,2,812,18,18,3,3,792,812,752,772)
CASES=[(w,2,0) for w in (48,64,4,16,32,40)]+[(48,n,0) for n in (1,3,99)]+[
       (w,0,0) for w in (4,12,48,64)]+[(4,0,99)]


def options(enabled):
    args=['-DOASIS_FLOW94','-DOASIS_RETRY94','-DOASIS_READY95','-DWAVE95','-DPERIOD94=24']
    if enabled:
        args.extend(['-DOASIS_STAGE95','-DOASIS_PRIME95'])
    return args


def report():
    if not __debug__:
        raise ValueError('checks required')
    t=AudioPreemption()
    for enabled in (False,True):
        t.run_arm('ce_flow94.c',*options(enabled),'-DGUARDS94')
    results=[]
    for wake,reject,prior in CASES:
        row=dict(wake_ms=wake,reject=reject,prior=prior)
        extra=[f'-DWAKE94={wake}','-DTRACE95']
        if reject:
            extra.append(f'-DREJECT94={reject}')
        if prior:
            extra.append(f'-DPRIOR95={prior}')
        for enabled,key in enumerate(('ready','prime')):
            values=t.run_arm('ce_flow94.c',*options(enabled),*extra)
            assert values[15:]==(START if reject else (0,)*16)
            a=row[key]=dict(zip(FIELDS,values[:15],strict=True))
            assert a['peak']==8 and not a['sample_errors'] and not a['driver_full']
            assert a['max_ms']<=84+wake-4 and a['wait_ms']%wake==0
            assert 1<=a['per_poll']<=2 and 1<=a['max_calls']<=21
            assert not a['immediate'] or enabled
            if prior or reject>=3 or (reject==2 and wake>=48 and not enabled):
                assert values[:6]==(12,4,14,8,1,16384)
            else:
                assert values[:3]==(40,40,128) and not a['remaining']
            if prior:
                assert a['max_calls']==21 and a['max_ms']==84 and not a['immediate']
        results.append(row)
    return dict(synthetic=True,initial_state_at_rejection=list(START),input_period_ms=24,
                capacity=8,packets=40,mono_samples=40960,results=results)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
