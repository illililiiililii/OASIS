"""Manual replay after a long idle. Keep the six-second rejection visible."""
from itertools import groupby,pairwise
import json
from check91_session import session,rows,ROOT,meter
from oasis92_sink import FLOOR


def repeat():
    if not __debug__:
        raise ValueError('checks required')
    android=rows('meter7-3')
    audio=meter('meter7-3')
    peaks=[json.loads(s) for s in (ROOT.parent/'astra92/sig11.out').read_bytes().splitlines()]
    assert all(0<b['t']-a['t']<2 for a,b in pairwise(peaks))
    assert all(0<b['elapsed']-a['elapsed']<2 for a,b in pairwise(android))
    assert all(r['streams']==1 and 0<=r['endpoint']<=1 and 0<=r['peak']<=1 for r in peaks)
    spans=[dict(service=x,endpoint=y,n=len(list(g))) for (x,y),g in groupby(
        peaks,lambda s:(s['peak']>FLOOR,s['endpoint']>FLOOR))]
    assert [s['service'] for s in spans]==[False,True,False,True]
    assert all(v['service']==v['endpoint'] for v in spans)
    assert [s[0] for s in audio['runs']]==['concurrent','inactive','concurrent']
    parts=[]
    for label,group in groupby(android,lambda v:v['e']):
        data=list(group)
        nearest=[min(peaks,key=lambda q:abs(q['t']-r['wall'])) for r in data]
        assert all(abs(p['t']-r['wall'])<1.1 for p,r in zip(nearest,data,strict=True))
        parts.append(dict(state=label,n=len(data),seconds=round(data[-1]['elapsed']-data[0]['elapsed'],3),
                          both=sum(min(p['peak'],p['endpoint'])>FLOOR for p in nearest)))
    assert parts[-1]['seconds']>98
    low,high=android[0]['t'],android[-1]['t']
    lcd,pics,video,inputs,repairs={},{},{},[],[]
    for line in (ROOT/'live7.out').read_bytes().splitlines():
        w=line.split()
        if not w:
            continue
        if w[0]==b'sink92':
            repairs.append(w[1].decode('ascii'))
        if w[0]==b'next-screen-ms':
            inputs.append(int(w[1]))
        if w[0] not in (b'live90',b'video92',b'pictures91') or not low<=float(w[1])<=high:
            continue
        key=float(w[1])
        if w[0]==b'live90':
            assert len(w)==19 and key not in lcd
            r=lcd[key]=list(map(float,w[1:]))
            assert r[9:14]==[1,1,1,0,0] and not r[17]
            if key==high:
                break
        elif w[0]==b'video92':
            assert w[2:4]==[b'1',b'0'] and int(w[5])==0
            video[key]=int(w[4])
        else:
            assert int(w[3])==0
            pics[key]=int(w[2])
    assert lcd.keys()==video.keys()==pics.keys()
    for row in android:
        t=row['t']
        assert (row['touch'],row['lcd'],row['pictures'],row['pc_video'])==(lcd[t][2],lcd[t][4],pics[t],video[t])
    assert repairs==['checking','recovered']
    periods=[]
    for a,b in pairwise(lcd):
        periods.append(dict(start=a,end=b,seconds=round(b-a,3),pictures=pics[b]-pics[a],
                            changes=int(lcd[b][4]-lcd[a][4])))
    failed=[v for v in periods if not 0<v['end']-v['start']<6]
    assert len(failed)==1 and failed[0]['seconds']==6 and all(v['pictures']>0 and v['changes']>0 for v in periods)
    try:
        session(7,3)
    except AssertionError:
        pass
    else:
        raise ValueError('six-second sampling gate unexpectedly passed')
    return dict(strict_sampling_passed=False,rejected=failed,states=parts,peaks=spans,
                span_s=round(high-low,3),touch_changes_ms=inputs[-4:],
                ratio=round((lcd[high][1]-lcd[low][1])/32768/(high-low),4),
                cores=round((lcd[high][8]-lcd[low][8])/(high-low),4),
                pictures=pics[high]-pics[low],lcd=int(lcd[high][4]-lcd[low][4]),
                min_pictures=min(s['pictures'] for s in periods),guidance=sum(
                    row['android']['players']['guidance']>0 for row in android))


if __name__=='__main__':
    print(json.dumps(repeat(),indent=2,allow_nan=False))
