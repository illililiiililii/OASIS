"""Authenticated PC50 session with an unmodified clock and near-live Windows levels."""
import json
from itertools import groupby, pairwise

from check91_session import ROOT, rows, session
from oasis92_sink import FLOOR


def report():
    if not __debug__:
        raise ValueError('checks required')
    android=rows('meter8-1')
    trace=session(8,1)
    assert trace['audio']['states']=={'concurrent':len(android)}
    assert trace['signal_sample_span_s']>98 and min(trace['changes_by_poll'])>0
    assert trace['receiver']==['closed','open']
    lo,hi=android[0]['t'],android[-1]['t']
    windows=[json.loads(s) for s in (ROOT.parent/'astra92/sig12.out').read_bytes().splitlines()]
    assert all(0<b['t']-a['t']<2 for a,b in pairwise(windows))
    assert all(r['streams']==1 and 0<=r['endpoint']<=1 and 0<=r['peak']<=1 for r in windows)
    levels=[]
    for state,group in groupby(windows,key=lambda r:(r['peak']>FLOOR,r['endpoint']>FLOOR)):
        samples=list(group)
        levels.append(dict(bt=state[0],endpoint=state[1],n=len(samples),
                           span_s=round(samples[-1]['t']-samples[0]['t'],3)))
    assert [(p['bt'],p['endpoint']) for p in levels]==[(False,False),(True,True),(False,False)]
    for r in android:
        assert r['boundary']==android[0]['boundary'] and r['streams']==1 and r['above_90dbfs']>0
        other=min(windows,key=lambda s:abs(s['t']-r['wall']))
        assert abs(other['t']-r['wall'])<1 and min(other['endpoint'],other['peak'])>FLOOR
    events,spaces,video,lcd=[],[],{},{}
    for line in (ROOT/'live8.out').read_bytes().splitlines():
        w=line.split()
        if not w:
            continue
        if w[0] in (b'phone92',b'sink92'):
            events.append(w[1].decode('ascii'))
        if w[0]==b'spacing92' and lo-.01<=float(w[1])<=hi+.01:
            assert w[2:4]==[b'1',b'0'] and len(w)==11
            spaces.append(list(map(float,w[1:])))
        if w[0] in (b'live90',b'video92') and lo<=float(w[1])<=hi:
            t=float(w[1])
            if w[0]==b'video92':
                assert w[2:4]==[b'1',b'0'] and int(w[5])==0
                video[t]=int(w[4])
            else:
                assert w[10:15]==[b'1',b'1',b'1',b'0',b'0'] and int(w[18])==0
                lcd[t]=int(w[5])
                if t==hi:
                    break
    assert events==['claimed','checking','recovered']
    assert video.keys()==lcd.keys() and all(s['pc_video']==video[s['t']] for s in android)
    for s,t in zip(spaces,lcd,strict=True):
        assert abs(s[0]-t)<.01
    for a,b in pairwise(spaces):
        assert a[3]<b[3] and a[4]<b[4] and a[7]<b[7]
        assert a[5]<=b[5] and a[8]<=b[8]
    assert all(lcd[a]<lcd[b] and video[a]<video[b] for a,b in pairwise(lcd))
    last=spaces[-1]
    return dict(trace=trace,levels=levels,receiver_events=events,
                pc_frames=video[hi]-video[lo],guidance_samples=sum(
                    s['android']['players']['guidance']>0 for s in android),
                projection_ms=dict(span=last[3],picture_max=last[5],picture_pending=last[6],
                                   lcd_max=last[8],lcd_pending=last[9]))


if __name__=='__main__':
    print(json.dumps(report(),allow_nan=False,indent=2))
