"""Validate all 30 LCD scans, USB credit order and virtual SAF output independently."""
from hashlib import sha256
import json
import math
import sys
import wave
from PIL import Image

from check89_bus import converted,event_log,pcm_bytes,samples
from check89_closed import check_periods
from check104_signal import stream,tone
from check194_route import frames
from check199_profile import ROOT,source,tag_for
from check199_extent import LAYOUT
from oasis64_stages import ROW


def pilot():
    return source(bytes(8)+pcm_bytes(round(2200*math.sin(math.tau*1200*i/16000)) for i in range(320)))


def writes(root,r,packet,trace):
    blob=(root/'stages64.bin').read_bytes()
    assert sha256(blob).hexdigest()==r['stage_sha']
    steps=[(t,k,v,n) for _,t,k,ch,v,n,_,_ in ROW.iter_unpack(blob) if ch==4 and k in (72,73)]
    if not trace:
        assert not steps
        return None
    assert steps and len(steps)%2==0
    accepted=[]
    for (t,op,a,b),(u,post,rc,n) in zip(steps[::2],steps[1::2],strict=True):
        assert t<=u and (op,post,a,b)==(72,73,0,n)
        assert n in (768,3840) and rc in (0,33)
        if not rc:accepted.append((u,n))
    credits=[t for t,d,ch,op,_ in r['ledger'] if (d,ch,op)==('rx',6,0x8004)]
    stop,=[t for t,d,ch,op,_ in r['ledger'] if (d,ch,op)==('tx',6,0x8002)]
    sent=[t for t,_ in r['external']['prompt']]
    assert len(credits)==len(sent)==12 and stop==credits[-1]
    assert all(sent[0]<=t<=stop for t,_ in accepted)
    if packet:
        assert [n for t,n in accepted]==[3840,3840,3840,768]*12
        for i,(tx,ack) in enumerate(zip(sent,credits,strict=True)):
            assert all(tx<=t<=ack for t,_ in accepted[4*i:4*i+4])
    # Do not equate submit spacing with audible silence. The driver may
    # be playing earlier slots. Identify which side of the submit boundary
    # contributed the delay, without attributing rc 33 to a specific API.
    interval,left,right=max((b-a,a,b) for (a,_),(b,_) in zip(accepted,accepted[1:]))
    busy=[u for u,op,rc,_ in steps if op==73 and rc==33 and left<u<right]
    gap=dict(ticks=interval,after_successes=sum(t<=left for t,_ in accepted),
             queued_bytes=sum(n for t,n in accepted if t<=left),
             busy=len(busy),first_busy_to_accept=right-busy[0] if busy else None,
             guide_sent=sum(left<=t<right for t in sent),
             guide_credits=sum(left<=t<right for t in credits),
             video_credits=sum(left<=t<right and (d,ch,op)==('rx',3,0x8004)
                               for t,d,ch,op,_ in r['ledger']))
    return dict(count=len(accepted),rejected=len(steps)//2-len(accepted),widest_submit_gap=gap,
                accepted_bytes=sum(n for _,n in accepted),short=sum(n==768 for _,n in accepted),
                by_credit=[sum(n for u,n in accepted if u<=t) for t in credits])


def capture(root,r):
    pcm=(root/'pilot44100.pcm').read_bytes()
    bus=(root/'bus44100.pcm').read_bytes()
    assert r['wave_pcm']==[[44100,len(pcm),sha256(pcm).hexdigest()]]
    assert sum(n for _,op,hz,n in r['wave'] if op==9 and hz==44100)==len(pcm)
    assert r['wave'][-1][1:]==[6,44100,0] and r['wave'][-2][1:]==[12,44100,0]
    s=r['capture']
    assert not r['saf']['pending'] and s['source']=='dma'
    assert not any(s.get(k) for k in ('dropped_source_frames','malformed_buffers','output_errors',
                                     'padded_frames','stock_media_muted','host_muted'))
    assert s['dma_media_bytes']==len(bus) and sha256(bus).hexdigest()==r['bus']['sha256']
    periods=s['dma_periods']
    dma=event_log(r['bus']['events'],periods)
    gain=s['host_level']*(s['stock_media_level']/35)
    with wave.open(str(root/'synthetic.wav'),'rb') as f:
        assert f.getparams()[:3]==(2,2,48000)
        assert 960<=f.getnframes()==s["source_span_frames"]<=48000*120
        check_periods(s,f.getnframes())
        actual=f.readframes(f.getnframes())
    assert b''.join(pcm_bytes(int(i*gain) for i in samples(chunk))
                    for chunk in converted(bus,periods))==actual
    return dma['count'],(pcm,bus,actual)


def audit(profile,n):
    root=ROOT/tag_for(profile,n)
    r=json.loads((root/'closed89.json').read_bytes())
    clock=json.loads((root/'clock89.json').read_bytes())
    assert clock['discovery'] and not clock['terminal_time_error']
    ((ms,utc),)=clock['elapsed_utc_ms']
    assert abs(ms-utc)<=2000
    assert r['external']['pilot199']==sha256(pilot()).hexdigest()
    size,_,pad=LAYOUT[profile]
    assert r['renderer']['voice199']==dict(profile=profile,preserved=505,bytes=size,padding=pad,physical=False)
    times=stream(r,voice199=True)
    for event in r['navi']['events']:
        with Image.open(root/('nav-'+event['name']+'.png')) as image:
            assert image.size==(800,480) and image.mode=='RGB'
            assert sha256(b'P6\n800 480\n255\n'+image.tobytes()).hexdigest()==event['image']
    begin=r['external']['prompt'][0][0]
    end=r['external']['decisions'][-1][2]
    concurrent=sum(q['channel']==3 and begin<=q['ack'][0]<end for q in r['endpoint']['acked'])
    assert concurrent>0
    expected=list(frames())[:30]
    assert [(a['h264_sha256'],s['sha256']) for a,s in zip(r['ack'],r['surfaces'],strict=True)]==expected
    trace=(root/'test.serial.log').read_bytes()
    for mark in (b'Android Auto projection listener stopped.',b'event=manual_session_ended_window_destroyed'):
        assert trace.count(mark)==1
    dma,channels=capture(root,r)
    levels=[tone(data,rate) for data,rate in zip(channels,(44100,44100,48000),strict=True)]
    return dict(tag=root.name,physical=False,synthetic=True,same_rgb565=30,guide=12,
                video_during_guide_and_tail=concurrent,wire_max_ticks=times,elapsed_ms=[ms,utc],dma_periods=dma,exact_sink=True,
                pilot=r['external']['pilot199'],reads_failed=trace.count(b'ReadDMA failed'),
                writes=writes(root,r,profile.endswith('Packet'),profile.startswith('Trace')),levels=levels,goodbye=True)


if __name__=='__main__':
    print(json.dumps(audit(*sys.argv[1:]),indent=2))
