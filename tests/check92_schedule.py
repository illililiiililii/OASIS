"""Account for all timed CPU allocation trials, including every refused projection."""
from hashlib import sha256
import json
from pathlib import Path

WORK=Path(__file__).resolve().parents[2]/'Workspace'
PREFIX='mtls89p92videoPendingDrainPairRows'
UTC=b'i30 CE TLS device UTC changed or expired during handshake.'


def one(suffix):
    root=WORK/'astra62'/(PREFIX+suffix)
    basename=root.name[6:]
    out=WORK/'astra92'/(basename+'.out')
    err=out.with_suffix('.err')
    raw=(root/'clock89.json').read_bytes()
    result=json.loads(raw)
    assert result['tick_hz']==32768
    initial,last=result['samples']
    assert initial==[0]*4
    observed=[list(map(int,line.split()[1:])) for line in out.read_bytes().splitlines()
              if line.startswith(b'filetime89 ')]
    assert observed==[[1,*initial],[2,*last]]
    ticks,ns,utc,error=last
    assert utc*32768-ticks*1000==error and ticks>0 and ns>0
    ((guest_ms,elapsed_ms),)=result['elapsed_utc_ms']
    assert elapsed_ms==utc and abs(guest_ms-ticks*1000/32768)<=1
    trace=(root/'test.serial.log').read_bytes()
    accepted=not result['terminal_time_error']
    assert accepted==result['discovery']
    record=dict(tag=root.name,clock_sha256=sha256(raw).hexdigest(),ticks=ticks,
                clock_sample_elapsed_ms=round(ns/1e6,3),utc_ms=utc,guest_ms=guest_ms,
                difference_ms=utc-guest_ms,service_discovery=accepted)
    if not accepted:
        assert abs(utc-guest_ms)>2000
        assert UTC in trace and not (root/'closed89.json').exists() and result['idle_in']==0
        assert b'RuntimeError: strict clock validation rejected synthetic run' in err.read_bytes()
        record['rejected']='UTC'
    else:
        assert abs(utc-guest_ms)<=2000 and UTC not in trace
        summary=json.loads((root/'closed89.json').read_bytes())
        assert summary['kind']=='drain92' and summary['resume_input92']==dict(first=32,second=10)
        if 'Fast' in suffix:
            assert 2<=summary['preferred92']<=4
            record.update(selected=summary['preferred92'],sources=summary['source92'])
    return record


def report():
    suffixes=('1','Combined1','CombinedSources1','CombinedSources2','CombinedSourcesFast1')
    items=[one(s) for s in suffixes]
    assert [r['service_discovery'] for r in items[:4]]==[True,False,False,False]
    return dict(scope='PC virtual ARM clock and discovery only',attempts=items)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    print(json.dumps(report(),indent=2,allow_nan=False))
