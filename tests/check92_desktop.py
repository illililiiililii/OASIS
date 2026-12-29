"""Manual PC50 handover. Aggregate scalar evidence only, no phone contents."""
import json
from itertools import pairwise, groupby

from check91_session import session, rows, ROOT
from oasis92_sink import FLOOR


def prior():
    starts,ends,cleanup = [],[],[]
    for row in (ROOT/'live6.out').read_bytes().splitlines():
        f=row.split()
        if len(f)==4 and f[0]==b'AA90':
            assert f[1] not in (b'goodbye',b'rejected')
            target={b'frame':starts,b'release':ends,b'cleanup':cleanup}.get(f[1])
            if target is not None:
                target.append(float(f[3]))
    assert len(starts)==len(ends)==len(cleanup)==2
    assert all(a<b<=c for a,b,c in zip(starts,cleanup,ends,strict=True))
    return [round(b-a,3) for a,b in zip(starts,cleanup,strict=True)]


def pause_resume():
    observations=[json.loads(s) for s in (ROOT.parent/'astra92/sig9.out').read_bytes().splitlines()]
    assert all(0<b['t']-a['t']<2 for a,b in pairwise(observations))
    assert all(s['streams']==1 and 0<=s['endpoint']<=1 and 0<=s['peak']<=1 for s in observations)
    runs=[dict(service=a,endpoint=b,count=len(list(items))) for (a,b),items in
          groupby(observations,key=lambda s:(s['peak']>FLOOR,s['endpoint']>FLOOR))]
    assert [(r['service'],r['endpoint']) for r in runs[:3]]==[(True,True),(False,False),(True,True)]
    assert runs[2]['count']>=10
    return runs


def report():
    samples = rows('meter7-1')
    low,high = samples[0]['t'],samples[-1]['t']
    trace = session(7,1)
    decoded,lcd,events = {},{},[]
    for line in (ROOT/'live7.out').read_bytes().splitlines():
        f=line.split()
        if not f:
            continue
        if f[0] in (b'phone92',b'sink92',b'A2DP91'):
            events.append(f[1].decode('ascii'))
        if f[0]==b'video92' and low<=float(f[1])<=high:
            t,opens,closes,count,reject,ms,total=map(float,f[1:])
            assert (opens,closes,reject)==(1,0,0)
            decoded[t]=(int(count),ms,total)
        if f[0]==b'live90' and low<=float(f[1])<=high:
            values=list(map(float,f[1:]))
            assert values[9:14]==[1,1,1,0,0] and not values[17]
            lcd[values[0]]=values
            if values[0]==high:
                break
    assert events==['unavailable','claimed','closed','open','checking','recovered'],events
    assert decoded.keys()==lcd.keys()
    assert all(0<b-a<6 and decoded[a][0]<decoded[b][0] and lcd[a][4]<lcd[b][4] for a,b in pairwise(lcd))
    assert all(s['boundary']==samples[0]['boundary'] and s['pc_video']==decoded[s['t']][0] for s in samples)
    assert trace['live_span_s']>98 and trace['audio']['states']=={'concurrent':len(samples)}
    assert min(trace['changes_by_poll'])>0
    assert all(s['streams']==1 and s['above_90dbfs']>0 for s in samples)
    sound=[json.loads(s) for s in (ROOT.parent/'astra92/sig8.out').read_bytes().splitlines()]
    assert all(0<b['t']-a['t']<2 for a,b in pairwise(sound))
    assert all(s['streams']==1 and 0<=s['endpoint']<=1 and 0<=s['peak']<=1 for s in sound)
    first=next(i for i,s in enumerate(sound) if s['peak']>FLOOR)
    assert first and all(s['endpoint']<=FLOOR for s in sound[:first])
    assert all(min(s['peak'],s['endpoint'])>FLOOR and s['above_90dbfs'] for s in sound[first:])
    assert sound[first]['t']<samples[0]['wall'] and sound[-1]['t']>=samples[-1]['wall']
    for sample in samples:
        closest=min(sound,key=lambda v:abs(v['t']-sample['wall']))
        assert abs(closest['t']-sample['wall'])<1
    frames,decode,total=(b-a for a,b in zip(decoded[low],decoded[high],strict=True))
    assert frames>0 and 0<decode<=total
    return dict(guest=trace,prior_window_to_cleanup_s=prior(),manual_pause_and_resume=pause_resume(),
                pc_frames=frames,decoded_ms=round(decode,3),transfer_inclusive_ms=round(total,3),
                cost_ms_per_frame=round(total/frames,4),min_lcd_per_poll=int(min(lcd[b][4]-lcd[a][4] for a,b in pairwise(lcd))),
                endpoint_and_service_samples=len(sound)-first,quiet_including_preroll=first,
                guidance_samples=sum(s['android']['players']['guidance']>0 for s in samples))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    print(json.dumps(report(),allow_nan=False,indent=2))
