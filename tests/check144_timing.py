"""Attribute closed audio gaps to actual dispatch, driver and video events."""
from array import array
from hashlib import sha256
import json
import sys

from check123_blocks import ROW,ROOT
from check127_display import ms,report
from check135_edges import measure
from check136_profiles import PREFIX,PROFILES


def inspect(n,variant):
    if not __debug__ or variant not in ('Lease','Fair','Ten','Recycle','Look'):
        raise ValueError('closed guidance only')
    grade=report(n,variant)
    nine=PROFILES[variant][1]
    suffix=('Nine' if nine else '')+variant+n
    folder=ROOT/(PREFIX+suffix)
    case=grade['candidate']
    edge=measure('Queue'+suffix,grade)
    data=json.loads((folder/'closed89.json').read_bytes())
    assert case['pending']==case['refused']==0 and case['submitted']==12
    assert data['guidance117']==[[1,44100,2,16]]
    assert len(data['surfaces'])==30 and all(s['ok'] for s in data['surfaces'])
    raw=(folder/'pilot44100.pcm').read_bytes()
    signal=case['signal']
    assert sha256(raw).hexdigest()==signal['waveout']['sha256']
    x=array('I',raw)
    assert x.itemsize==4 and len(x)==signal['waveout']['frames']
    active=[i for i,s in enumerate(x) if s]
    gaps=[(a+1,b-a-1) for a,b in zip(active,active[1:]) if b-a>1]
    assert max((count for _,count in gaps),default=0)==signal['waveout']['internal_zero_frames']
    base=data['external']['prompt'][0][0]
    events=[(tick-base,a,b) for _,tick,op,ch,a,b,_,_ in
            ROW.iter_unpack((folder/'stages64.bin').read_bytes()) if (op,ch)==(132,3)]
    assert not events or variant in ('Fair','Recycle','Look')
    assert all(0<=cursor<9 and not size for t,cursor,size in events)
    delayed=[]
    for block,q,w,a in zip(grade['blocks'],case['packets'],case['writes'],case['credits'],strict=True):
        deferrals=[ms(t) for t,cursor,b in events if q<=t<=w]
        if block['total_ms']>=20 or deferrals:
            delayed.append(dict(block=block['index'],queued_ms=ms(q),submitted_ms=ms(w),ack_ms=ms(a),
                ack_delay_ms=block['total_ms'],busy=block['first_busy'],
                present_ms=block['present_ms'],deferred_at_ms=deferrals))
    if variant in ('Recycle','Look'):
        # All writes through the initial ring are first use. The tenth
        # write must succeed before a recycled ring can defer anything.
        assert all(t>case['writes'][9] for t,_,_ in events)
    assert sum(len(b['deferred_at_ms']) for b in delayed)==len(events)
    from check142_panel import pcm_spans
    spans=pcm_spans(folder,signal)
    assert not data['capture']['reset_discard_bytes']
    continuous=all(not signal[src]['internal_zero_frames'] and
                   abs(1000*count-240*signal[src]['rate'])<=1000 for src,count in spans.items())
    durations={k:signal[k]['span_ms'] for k in ('waveout','dma','post_dma')}
    return dict(profile=variant,trial=int(n),synthetic=True,physical=False,frames=grade['matched'],
                layout=data['renderer']['lease141'],edge=edge,deferrals=len(events),delayed=delayed,
                gaps=[dict(offset=a-active[0],silent_frames=b) for a,b in gaps],durations=durations,
                reset_discard_bytes=data['capture']['reset_discard_bytes'],
                active_frames=spans,continuous=continuous)


if __name__=='__main__':
    print(json.dumps(inspect(*sys.argv[1:]),indent=2))
