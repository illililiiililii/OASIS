"""Same ARM guidance dispatcher, a real busy write just before USB receive."""
import json
from test_ce_audio_preemption import AudioPreemption


def report():
    if not __debug__:
        raise ValueError('checks required')
    t=AudioPreemption()
    def run(ready,*args):
        opts=['-DOASIS_FLOW94','-DOASIS_RETRY94','-DPERIOD94=24']
        if ready:
            opts.append('-DOASIS_READY95')
        return t.run_arm('ce_flow94.c',*opts,*args)
    for enabled in False,True:
        run(enabled,'-DGUARDS94')
    fields=('accepted','credits','blocks','peak','per_poll','remaining','elapsed_ms',
            'sample_errors','driver_full','wait_calls','wait_ms','max_ms','lag_ms')
    table=[]
    for n,wake in [(0,4),(1,4),(3,4),(1,12),(1,16),(1,32),(1,40),(1,48),(1,64),(99,4)]:
        row=dict(prior_rejections=n,actual_wake_ms=wake)
        options=[f'-DWAKE94={wake}']
        if n:
            options.append(f'-DPRIOR95={n}')
        for enabled,key in enumerate(('retry','ready')):
            r=dict(zip(fields,run(enabled,*options),strict=True))
            assert r['peak']==8 and 1<=r['per_poll']<=2 and not r['sample_errors']
            assert r['max_ms']<=84+wake-4 and not r['wait_ms']%wake
            if r['accepted']==40:
                assert r['credits']==40 and r['blocks']==128 and not r['remaining']
            else:
                assert r['accepted']-r['credits']==8 and r['remaining']==16384
            if not n or enabled and n<=3:
                assert r['accepted']==40
            if n and not enabled or n==99:
                assert r['accepted']<40
            row[key]=r
        table.append(row)
    return dict(synthetic=True,usb_interval_ms=24,packets=40,samples=40960,cases=table)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
