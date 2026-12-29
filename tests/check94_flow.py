"""Bounded ARM measurements using a fixed, independent synthetic USB release schedule."""
import json
from test_ce_audio_preemption import AudioPreemption


def compare():
    if not __debug__:
        raise ValueError('verification required')
    t=AudioPreemption()
    t.run_arm('ce_flow94.c','-DOASIS_FLOW94','-DPERIOD94=24','-DGUARDS94')
    table=[]
    for period in 64,48,32,24,14:
        names=('accepted','credits','blocks','peak','writes_per_poll','remaining','end_ms',
               'bad_samples','busy','deferred','slept_ms','longest_ms','last_dispatch_lag_ms')
        row=dict(arrival_ms=period)
        for label,flags in (('carry93',()),('flow94',('-DOASIS_FLOW94',))):
            values=t.run_arm('ce_flow94.c','-DPERIOD94='+str(period),*flags)
            data=dict(zip(names,values,strict=True))
            assert data['peak']<=8 and data['writes_per_poll']<=2 and not data['bad_samples']
            assert data['longest_ms']<=84
            if label=='flow94' or period==64:
                assert values[:3]==(40,40,128) and not data['remaining']
            else:
                assert data['accepted']<40 and data['accepted']-data['credits']==8
                assert data['remaining']==16384 and not data['slept_ms']
            row[label]=data
        if period==64:
            assert row['carry93']==row['flow94']
        table.append(row)
    return dict(source='synthetic ARM',rate_hz=16000,prompt_bytes=2048,packet_count=40,
                wake_ms=4,slots=4,patterns=table)


if __name__=='__main__':
    print(json.dumps(compare(),indent=2))
