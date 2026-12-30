"""Compare bounded idle-IN teardown, retaining the original negative control."""
from hashlib import sha256
import json
import sys

from check100_trace import ROOT,TRACE
from check104_external import TAG
from check104_signal import audit,stream


def result(n,candidate):
    folder=ROOT/(TAG+('WaitPresent' if candidate else 'Wait')+n)
    path=folder/'closed89.json'
    r=json.loads(path.read_bytes())
    assert r['renderer']['trial']==TRACE[1] and not r['renderer']['physical']
    assert r['kind']=='retire' and r['stop']=='guest_stopped'
    assert r['exit_seen'] is candidate and r['cleanup_timeout'] is not candidate
    assert r['idle_requests'] and not r['pending_at_exit'] and not r['endpoint']['pending']
    assert r['tls'] and r['guest_version'] and r['lcd'] and r['goodbye'] and r['navi']['steady']
    assert r['video']==r['frames']==len(r['surfaces'])==30 and all(a['ok'] for a in r['surfaces'])
    assert r['guide']==12 and not r['asc'] and not r['audio_sent'] and 4 not in r['advertised']
    assert r['external']['mode']=='done' and r['ack'][0]['keyframe']
    assert sha256((folder/'stages64.bin').read_bytes()).hexdigest()==r['stage_sha']
    assert sha256((folder/'pilot44100.pcm').read_bytes()).hexdigest()==r['wave_pcm'][0][2]
    clock=json.loads((folder/'clock89.json').read_bytes())
    assert clock['discovery'] and not clock['terminal_time_error']
    ((ticks,utc),)=clock['elapsed_utc_ms']
    assert abs(ticks-utc)<=2000
    stream(r)
    last,=[m[0] for m in r['ledger'] if m[1:]==['rx',0,16,'']]
    delta=r['end']-last
    assert delta>=0 and (candidate or delta>=2_001_307)
    log=(folder/'test.serial.log').read_bytes()
    assert log.count(b'FF10: closed')==log.count(b'O61 release')==1
    for mark in (b'Android Auto projection listener stopped.',b'event=manual_session_ended_window_destroyed'):
        assert log.count(mark)==int(candidate)
    return r,dict(complete=candidate,after_goodbye_ticks=delta,
                  after_goodbye_guest_ms=round(delta*1000/32768,3),idle_requests=r['idle_requests'],
                  pending=r['pending_at_exit'],trace=sha256(path.read_bytes()).hexdigest())


def compare(old,new):
    if not __debug__ or not all(s.isascii() and s.isdecimal() for s in (old,new)):
        raise ValueError('completed isolated run numbers required')
    a,before=result(old,False)
    b,after=result(new,True)
    assert 'present109' not in a
    # Display contents must be identical. Report independent clocks separately.
    for left,right in zip(a['surfaces'],b['surfaces'],strict=True):
        assert {k:v for k,v in left.items() if k not in ('tick','ns')}=={
            k:v for k,v in right.items() if k not in ('tick','ns')}
    for run,target in ((a,before),(b,after)):
        times=[p['tick'] for p in run['surfaces']]
        assert len(times)==30 and all(n['ns']>=0 for n in run['surfaces'])
        gaps=[y-x for x,y in zip(times,times[1:])]
        assert min(gaps)>0
        target['max_video_gap_ms']=round(max(gaps)*1000/32768,3)
        target['frame_span_ticks']=times[-1]-times[0]
    for k in ('renderer','wave_pcm','advertised'):
        assert a[k]==b[k],k
    assert [x['h264_sha256'] for x in a['ack']]==[x['h264_sha256'] for x in b['ack']]
    assert [x[1:] for x in a['ledger']]==[x[1:] for x in b['ledger']]
    return dict(control=before,candidate=after,physical=False,media_equal=True,
                control_censored=True,signal=audit(new,waiting=True,present109=True))


if __name__=='__main__':
    print(json.dumps(compare(*sys.argv[1:]),indent=2))
