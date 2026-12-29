"""Reproduce a transient WaveOut busy return under a full USB prompt queue."""
import json
from test_ce_audio_preemption import AudioPreemption


def report():
    if not __debug__:
        raise ValueError('checks required')
    t=AudioPreemption()
    def run(retry,*extra):
        args=['-DOASIS_FLOW94','-DPERIOD94=24']
        if retry:
            args.append('-DOASIS_RETRY94')
        return t.run_arm('ce_flow94.c',*args,*extra)
    for trial in (False,True):
        run(trial,'-DGUARDS94')
    keys=('accepted','credits','blocks','peak','per_poll','remaining','elapsed_ms',
          'sample_errors','driver_full','wait_calls','wait_ms','max_ms','lag_ms')
    cases=[]
    for reject,wake in [(0,4),(1,4),(3,4),(1,12),(1,16),(1,32),(99,4)]:
        args=['-DWAKE94='+str(wake)]
        if reject:
            args.append('-DREJECT94='+str(reject))
        item=dict(reject=reject,wake_ms=wake)
        for enabled,key in enumerate(('pressure','retry')):
            v=run(enabled,*args)
            r=dict(zip(keys,v,strict=True))
            assert r['peak']==8 and 1<=r['per_poll']<=2 and not r['sample_errors']
            assert r['max_ms']<=84+wake-4 and not r['wait_ms']%wake
            if r['accepted']==40:
                assert r['credits']==40 and r['blocks']==128 and not r['remaining']
            else:
                assert r['accepted']-r['credits']==8 and r['remaining']==16384
            if not reject or enabled and reject<=3 and wake==4:
                assert r['accepted']==40
            if reject and not enabled or reject==99:
                assert r['accepted']<40
            item[key]=r
        if not reject:
            assert item['pressure']==item['retry']
        cases.append(item)
    return dict(synthetic=True,usb_interval_ms=24,packets=40,samples=40960,cases=cases)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
