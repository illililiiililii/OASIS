"""Compare virtual peers with identical input, never infer handset or speaker throughput."""
import json
from hashlib import sha256
from statistics import median
import sys
from check89_closed import audit
from check89_wire import blocked,intervals
from check89_extent import ROOT,OUT


def ledger(samples):
    v=[intervals(x) for x in samples if x['code']==0]
    out=dict(count=len(v),bytes=sum(x['bytes'] for x in v))
    for kind in ('ticks','ms'):
        out[kind]={k:round(median(x[kind][k] for x in v),3) for k in v[0][kind]}
        out[kind]['sum']=round(sum(x[kind]['total'] for x in v),3)
    out['ratio']=round(out['ticks']['sum']/out['ms']['sum']/32.768,4)
    return out


def study(tag):
    assert __debug__ and tag.isalnum() and tag.startswith('mtls89')
    d=audit(tag)
    p=ROOT/tag
    src=(p/'closed89.json').read_bytes()
    assert sha256(src).hexdigest()==d['digest']
    r=json.loads(src)
    raw=(p/'test.serial.log').read_bytes()
    expected={'one-slot GDI video worker started':int(d['kind'] in ('plane','retire','yield','prime92','gap92','color92','uy92','inline90','fair90')),
              'FF10: opened scalar':1,'FF10: first 800x480':1,'FF10: DD accepted I420':1,
              'FF10: closed':1,'FF10: quarantined':0,'FF10: GDI fallback':0,
              'VID23 ACK':42,'projection frame presented':1,'worker unavailable':0}
    for text,n in expected.items():
        assert raw.count(text.encode())==n,(text,n,raw.count(text.encode()))
    items=r['endpoint']['acked']
    result=dict(guest=tag,trace=d['digest'],serial_sha256=sha256(raw).hexdigest(),markers=expected,
                audio=d['wave_bytes'],pcm=d['markers']['frames'],stream=d['stream'],
                marks={k:d['markers'][k] for k in ('music','guide','coincident','max_unmarked_ms')})
    for n,ch in [('video',3),('music',4),('guide',6)]:
        selected=[i for i in items if i['channel']==ch]
        result[n]=ledger(selected)
        if ch!=3:
            result[n].update(blocked(items,ch))
    return result


if __name__=='__main__':
    assert len(sys.argv)>1
    for t in sys.argv[1:]:
        report=study(t)
        payload=(json.dumps(report,indent=2)+'\n').encode()
        target=OUT/(t+'-mix.json')
        if target.exists():assert target.read_bytes()==payload
        else:
            with target.open('xb') as f:f.write(payload)
        print(t,report['video']['ticks'],report['music']['ticks'],
              report['music']['reads_before_ack'],report['guide']['reads_before_ack'],report['marks'])
