"""ARM-only, deterministic interleaving. Never connects to any device."""
import json
from test_ce_audio_preemption import AudioPreemption


def compare():
    if not __debug__:
        raise ValueError('checks required')
    runner=AudioPreemption()
    columns=('accepted','credits','writes','queued_peak','max_per_poll','pending_bytes',
             'elapsed_ms','bad_samples','driver_busy')
    flags=('-DOASIS_PROMPT92','-DOASIS_PLAYBACK_FOUR','-DOASIS_TEST_SLOTS93')
    result=[]
    patterns=((32,32,32,32),(8,56,56,8),(8,16,40,64),(64,24,24,16),
              (40,24,16,48),(12,52,12,52),(8,8,48,64),(20,44,44,20))
    for i,pattern in enumerate(patterns):
        item={'poll_ms':pattern}
        for name,extra in [('prompt92',()),('carry93',('-DOASIS_CARRY93',))]:
            row=runner.run_arm('ce_prompt92.c',*flags,'-DOASIS_JITTER93='+str(i),*extra)
            entry=dict(zip(columns,row,strict=True))
            assert entry['bad_samples']==0 and entry['max_per_poll']==2
            if name=='prompt92' and i in (1,2,3,5,6):
                assert row[0]-row[1]==row[3]==8 and row[5]==16384 and row[0]<40
            else:
                assert row[:3]==(40,40,128) and row[3]<8 and row[5]==0
            if name=='carry93':
                assert row[3]<=4
            item[name]=entry
        result.append(item)
    return dict(source='ARM synthetic ramp',packets=40,packet_bytes=2048,packet_period_ms=64,
                driver_slots=4,output_ms=20,patterns=result)


if __name__=='__main__':
    print(json.dumps(compare(),indent=2))
