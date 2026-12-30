"""Align compressed music restart, driver, SDMA and PCM evidence in closed PC63 trials."""
from hashlib import sha256
from itertools import groupby
from functools import lru_cache
import json
import sys
import wave
from check89_match import templates,match,difference
from check89_bus import converted,event_log,pcm_bytes,samples
from check112_audit import ROOT,TAGS,audit
from oasis64_stages import ROW

patterns=lru_cache(None)(templates)


def silence(data,rate):
    if not data or len(data)%4:
        raise ValueError('whole stereo S16 frames required')
    result=[]
    for zero,group in groupby(enumerate(memoryview(data).cast('I')),key=lambda x:x[1]==0):
        if zero:
            start=next(group)[0]
            size=1+sum(1 for _ in group)
            if start and start+size<len(data)//4:
                result.append((start,size))
    return [(at,round(size*1000/rate,3)) for at,size in result]


def levels(data,rate):
    table=match(difference(data),patterns(rate),rate)
    assert len(table)==256
    seen=[p for p,_,_ in table if p is not None]
    left=[p for p,_,_ in table[:128] if p is not None]
    right=[p for p,_,_ in table[128:] if p is not None]
    assert left and right and max(left)<min(right)
    gaps=silence(data,rate)
    turn=[ms for at,ms in gaps if max(left)<at<min(right)]
    rest=[ms for at,ms in gaps if at<=max(left) or at>=min(right)]
    return dict(rate=rate,sha256=sha256(data).hexdigest(),found=len(seen),
                missing=[i for i,(p,_,_) in enumerate(table) if p is None],
                ambiguous=[i for i,(_,_,q) in enumerate(table) if q is not None],
                unordered=sum(a>=b for a,b in zip(seen,seen[1:])),
                turn_zero_ms=max(turn,default=0),other_zero_ms=max(rest,default=0),
                longest_zero_ms=max((n for _,n in gaps),default=0))


def restart(r,folder):
    rows=(folder/'stages64.bin').read_bytes()
    assert sha256(rows).hexdigest()==r['stage_sha']
    packets=[x for x in r['endpoint']['acked'] if x['channel']==4 and not x['code']]
    assert len(packets)==66
    prev,a=packets[32:34]
    t0=a['queued'][0]
    stop,start,data=[t for t,d,c,op,_ in r['ledger'] if d=='tx' and c==4 and
                     prev['ack'][0]<t<=t0 and op in (0x8002,0x8001,0)]
    assert stop==start==data==t0
    events=[(t,k,h,z) for _,t,k,ch,h,z,_,_ in ROW.iter_unpack(rows)
            if t0<=t<packets[34]['queued'][0] and ch==4 and k in (1,74,78,79,11,72,73,2)]
    assert [k for _,k,_,_ in events]==[1,1,1,74,78,79,11,72,73,2],events
    assert [h for _,_,h,_ in events[:3]]==[0x8002,0x8001,0]
    assert events[6][2]==4096 and events[7][3]==events[8][3]==3840
    _,_,receive,submit,begin,end,complete,write,done,_=[e[0] for e in events]
    def ms(a,b):
        assert a<=b
        return round((b-a)*1000/32768,3)
    return dict(previous_ack_to_stop=ms(prev['ack'][0],t0),queue_to_data=ms(t0,receive),
                data_to_job=ms(receive,submit),dispatch=ms(submit,begin),decode=ms(begin,end),
                decoded_to_write=ms(complete,write),write=ms(write,done),
                queue_to_ack=ms(t0,a['ack'][0]),read_to_ack=ms(a['fragments'][-1]['final'][0],a['ack'][0]))


def trial(n,ref):
    if not __debug__ or not n.isascii() or not n.isdecimal() or not (n in ('1662','1701') or n.startswith('172')):
        raise ValueError('isolated numbered trials only')
    folder=ROOT/(TAGS[63]+n)
    r=json.loads((folder/'closed89.json').read_bytes())
    review=audit(n)
    if n=='1662':
        saved=json.loads((folder/'preferences166.json').read_bytes())['second']
    else:
        saved=json.loads((folder/('route170.json' if n.startswith('170') else 'route172.json')).read_bytes())
    assert saved==json.loads(json.dumps(review))
    if n.startswith('172'):
        from check172_route import NEW
        assert r['renderer']['aac172']['sha256']==NEW
    assert review['visits']==23
    return measure(n,folder,r,ref,review['signal'])


def measure(n,folder,r,ref,signal):
    assert r['pilot']==ref['pilot']
    for series,key in [('surfaces','sha256'),('ack','h264_sha256')]:
        assert len(r[series])==42 and [a[key] for a in r[series]]==[a[key] for a in ref[series]]
    video=[t for t,d,ch,op,_ in r['ledger'] if (d,ch,op)==('rx',3,0x8004)]
    assert len(video)==42 and all(a<b for a,b in zip(video,video[1:]))
    def gap(ticks):
        return round(max(y-x for x,y in zip(ticks,ticks[1:]))*1000/32768,3)
    sink=r['capture']
    assert not any(sink.get(k,0) for k in ('reset_discard_bytes','queued_bytes','output_errors',
                                            'dropped_source_frames','stock_media_muted','host_muted'))
    pcm=(folder/'pilot44100.pcm').read_bytes()
    bus=(folder/'bus44100.pcm').read_bytes()
    assert r['wave_pcm']==[[44100,len(pcm),sha256(pcm).hexdigest()]]
    assert len(bus)==sink['dma_media_bytes'] and r['bus']['sha256']==sha256(bus).hexdigest()
    periods=sink['dma_periods']
    dma=event_log(r['bus']['events'],periods)
    gain=sink['host_level']*(sink['stock_media_level']/35)
    predicted=b''.join(pcm_bytes(int(i*gain) for i in samples(chunk)) for chunk in converted(bus,periods))
    with wave.open(str(folder/'synthetic.wav'),'rb') as f:
        assert f.getparams()[:3]==(2,2,48000)
        actual=f.readframes(f.getnframes())
    assert predicted==actual
    return dict(trial=n,restart_ms=restart(r,folder),first30_max_ms=gap(video[:30]),
                park_ms=gap(video[29:31]),last12_max_ms=gap(video[30:]),markers=signal,
                driver=levels(pcm,44100),bus=levels(bus,44100),sink=levels(actual,48000),
                dma=dma['count'],periods=periods,exact_sink=True)


if __name__=='__main__':
    ref=json.loads((ROOT/(TAGS[63]+'1701')/'closed89.json').read_bytes())
    print(json.dumps(dict(synthetic=True,physical=False,same_lcd=True,same_h264=True,
                          runs=[trial(n,ref) for n in sys.argv[1:]]),indent=2))
