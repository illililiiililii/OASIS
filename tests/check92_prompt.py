"""Report only synthetic counters from the two isolated ARM projection tests."""
import json
from test_ce_audio_preemption import AudioPreemption


def compare():
    if not __debug__:
        raise ValueError('normal test runner required')
    runner=AudioPreemption()
    runs=[]
    keys=('accepted','credits','wave_blocks','max_queued','max_per_poll','pending_bytes',
          'fixture_ms','bad_samples')
    for flags in ((),('-DOASIS_PROMPT92',)):
        row=dict(zip(keys,runner.run_arm('ce_prompt92.c',*flags),strict=True))
        runs.append(row)
    base,trial=runs
    assert base['max_queued']==8 and base['accepted']-base['credits']==8
    assert base['pending_bytes']==16384 and base['accepted']<40
    assert trial['accepted']==trial['credits']==40 and trial['wave_blocks']==128
    assert trial['max_queued']<8 and trial['max_per_poll']==2 and trial['pending_bytes']==0
    assert all(not r['bad_samples'] for r in runs)
    return dict(packets=40,bytes_per_packet=2048,packet_interval_ms=64,poll_interval_ms=32,
                sample_rate_hz=16000,stereo_output_hz=48000,baseline=base,trial=trial)


if __name__=='__main__':
    print(json.dumps(compare(),indent=2,allow_nan=False))
