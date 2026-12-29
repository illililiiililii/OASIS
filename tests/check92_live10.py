"""Aggregate PC UYVY, CE, real BT and endpoint measurements. No raw user data."""
from itertools import pairwise, groupby
import json

from check91_session import ROOT, rows, session, meter
from oasis92_sink import FLOOR


def report():
    if not __debug__:
        raise ValueError('checks required')
    directory=ROOT.parent/'astra92'
    activity=rows('meter10-1')
    trace=meter('meter10-1')
    assert [k for k,n in trace['runs']]==['concurrent','inactive','concurrent']
    assert all(0<b['elapsed']-a['elapsed']<2 for a,b in pairwise(activity))
    audio=[json.loads(s) for s in (directory/'sig13.out').read_bytes().splitlines()]
    assert all(0<b['t']-a['t']<2 for a,b in pairwise(audio))
    assert all(s['streams']==1 and 0<=s['peak']<=1 and 0<=s['endpoint']<=1 for s in audio)
    start=json.loads((directory/'trigger13.out').read_bytes())['start']
    on=next(i for i,s in enumerate(audio) if s['first'] is not None)
    assert on>0 and all(max(s['peak'],s['endpoint'])<=FLOOR for s in audio[:on])
    assert audio[0]['t']<start/1000<audio[on]['first']<activity[0]['wall']
    levels=[dict(bt=a,output=b,n=len(list(g))) for (a,b),g in groupby(
        audio,key=lambda s:(s['peak']>FLOOR,s['endpoint']>FLOOR))]
    matched=[]
    for label,g in groupby(activity,key=lambda r:r['e']):
        points=list(g)
        closest=[min(audio,key=lambda p:abs(p['t']-s['wall'])) for s in points]
        assert all(abs(s['wall']-p['t'])<1 for s,p in zip(points,closest,strict=True))
        matched.append(dict(state=label,n=len(points),seconds=round(points[-1]['elapsed']-points[0]['elapsed'],3),
                            both=sum(min(p['peak'],p['endpoint'])>FLOOR for p in closest)))
    assert matched[0]['seconds']>98
    lo,hi=activity[0]['t'],activity[-1]['t']
    lcd,frames,decoded,pack,spacing={},{},{},{},[]
    events,inputs,marks=[],[],{}
    for line in (ROOT/'live10.out').read_bytes().splitlines():
        r=line.split()
        if not r:
            continue
        if r[0] in (b'phone92',b'sink92',b'A2DP91'):
            events.append(r[1].decode('ascii'))
        if r[0]==b'AA90' and r[1] in (b'attach',b'auth',b'frame'):
            assert r[1] not in marks
            marks[r[1]]=float(r[-1])
        if r[0]==b'next-screen-ms':
            inputs.append(int(r[1]))
        if r[0]==b'spacing92' and lo-.01<=float(r[1])<=hi+.01:
            assert r[2:4]==[b'1',b'0']
            spacing.append(list(map(float,r[1:])))
        if r[0] not in (b'uy92',b'video92',b'pictures91',b'live90'):
            continue
        t=float(r[1])
        if not lo<=t<=hi:
            continue
        if r[0]==b'live90':
            v=lcd[t]=list(map(float,r[1:]))
            assert v[9:14]==[1,1,1,0,0] and not v[17]
            if t==hi:
                break
        if r[0]==b'uy92':
            assert int(r[3])==0
            pack[t]=(int(r[2]),float(r[4]))
        if r[0]==b'video92':
            assert r[2:4]==[b'1',b'0'] and int(r[5])==0
            decoded[t]=(int(r[4]),float(r[6]),float(r[7]))
        if r[0]==b'pictures91':
            assert int(r[3])==0
            frames[t]=int(r[2])
    assert marks[b'attach']<marks[b'auth']<marks[b'frame']
    assert events==['claimed','closed','open','checking','signal']
    assert lcd.keys()==frames.keys()==decoded.keys()==pack.keys()
    for t,s in zip(lcd,spacing,strict=True):
        assert abs(t-s[0])<.01 and pack[t][0]==decoded[t][0] and s[4]==frames[t]
    for point in activity:
        t=point['t']
        assert point['boundary']==activity[0]['boundary']
        assert (point['touch'],point['lcd'],point['pictures'],point['pc_video'])==(
            lcd[t][2],lcd[t][4],frames[t],decoded[t][0])
    rejected=[]
    for a,b in pairwise(lcd):
        delta=frames[b]-frames[a]
        changes=int(lcd[b][4]-lcd[a][4])
        assert delta>0 and changes>0
        if not 0<b-a<6:
            rejected.append(dict(a=a,b=b,pictures=delta,lcd=changes))
    assert rejected and rejected[0]['a']==783.45 and rejected[0]['b']==789.45
    try:
        session(10,1)
    except AssertionError:
        pass
    else:
        raise ValueError('sample rejection lost')
    span=hi-lo
    pictures=frames[hi]-frames[lo]
    count=pack[hi][0]-pack[lo][0]
    last=spacing[-1]
    return dict(strict_sampling_passed=False,rejected=rejected,levels=levels,matched=matched,
                first_signal_after_request_ms=round(audio[on]['first']*1000-start),
                events=events,inputs_to_change_ms=inputs,attach_to_first_s=round(marks[b'frame']-marks[b'attach'],3),
                active_guidance=sum(s['android']['players']['guidance']>0 for s in activity),
                seconds=round(span,3),speed=round((lcd[hi][1]-lcd[lo][1])/32768/span,4),
                cores=round((lcd[hi][8]-lcd[lo][8])/span,4),decoded=count,pictures=pictures,
                picture_rate=round(pictures/span,3),lcd=int(lcd[hi][4]-lcd[lo][4]),
                decoder_ms_per_picture=round((decoded[hi][1]-decoded[lo][1])/count,4),
                transfer_inclusive_ms=round((decoded[hi][2]-decoded[lo][2])/count,4),
                conversion_inclusive_ms=round((pack[hi][1]-pack[lo][1])/count,4),
                projection_ms=dict(span=last[3],picture_max=last[5],picture_pending=last[6],
                                   lcd_max=last[8],lcd_pending=last[9]))


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
