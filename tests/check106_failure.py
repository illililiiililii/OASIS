"""Preserve a failed simultaneous presentation. Never produce a success report."""
from hashlib import sha256
import json
from check104_external import TAG,verify
from check100_trace import ROOT
from check104_signal import stream


def diagnosis():
    if not __debug__:
        raise ValueError('assertions required')
    folder=ROOT/(TAG+'Packed1')
    raw=(folder/'closed89.json').read_bytes()
    d=json.loads(raw)
    try:
        verify(d)
    except AssertionError:
        pass
    else:
        raise ValueError('expected a rejected trial')
    assert d['worker_profile']=='Packed' and d['worker105']==1 and d['goodbye']
    assert d['stop']=='guest_stopped' and d['exit_seen'] and d['tls']
    assert d['guide']==len(d['external']['prompt'])==12
    assert d['video']==len(d['surfaces'])==len(d['ack'])==30
    assert all(s['ok'] for s in d['surfaces'])
    ref=json.loads((ROOT/(TAG+'1')/'closed89.json').read_bytes())
    for key,field in [('ack','h264_sha256'),('surfaces','sha256')]:
        assert [x[field] for x in d[key]]==[x[field] for x in ref[key]]
    assert set(a for t,a in d['external']['prompt'])=={3}
    video=d['surfaces']
    queued=d['external']['prompt'][0][0]
    last=max(p['ack'][0] for p in d['endpoint']['acked'] if p['channel']==6)
    assert video[2]['tick']<=queued<last<video[3]['tick']
    return dict(passed=False,physical=False,synthetic=True,source=sha256(raw).hexdigest(),
                comparison='guide104-active.json',unchanged_video=30,guide_acks=12,
                video_ack_during_guidance=0,third_tick=video[2]['tick'],first_prompt=queued,
                last_prompt_ack=last,fourth_tick=video[3]['tick'],clock_hz=32768,
                max_ack_ticks=stream(d),read_dma_failed=(folder/'test.serial.log').read_bytes().count(b'ReadDMA failed'))


if __name__=='__main__':
    print(json.dumps(diagnosis(),indent=2))
