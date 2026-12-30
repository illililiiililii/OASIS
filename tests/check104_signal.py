"""Offline proof for the virtual external route. No acoustic or A2DP claim."""
from array import array
from hashlib import sha256
import json
from math import cos,sin,tau
import sys
import wave

from check89_closed import check_periods
from check89_wire import intervals


def tone(raw,rate):
    assert sys.byteorder=='little' and rate in (44100,48000)
    n=rate//50
    assert 4*n<=len(raw)<=rate*4*120 and len(raw)%4==0
    pcm=array('h',raw)
    # Same 20 ms Hann windows and coherent 1200 Hz criterion as check89_closed.
    ref=[complex(cos(tau*i*1200/rate),sin(tau*i*1200/rate))*
         (.5-.5*cos(tau*i/n))*4/n for i in range(n)]
    hits=[]
    for k in range(0,len(pcm)-2*n+1,2*n):
        u,v=[sum(x*y for x,y in zip(pcm[k+j:k+2*n:2],ref,strict=True)) for j in (0,1)]
        if min(abs(u),abs(v))>95 and abs(u+v)>1.8*max(abs(u),abs(v)):
            hits.append(k//(2*n))
    assert hits,'no coherent stereo guidance marker'
    # Exact digital zero only. Exclude leading and trailing silence.
    first=last=None
    longest=0
    for t in range(len(pcm)//2):
        if pcm[t*2] or pcm[t*2+1]:
            if first is None:
                first=t
            else:
                longest=max(longest,t-last-1)
            last=t
    return dict(rate=rate,frames=len(pcm)//2,peak=max(map(abs,pcm)),hits20ms=hits,
                internal_zero_frames=longest,internal_zero_ms=round(longest*1000/rate,3),
                span_ms=round((last-first+1)*1000/rate,3),
                sha256=sha256(raw).hexdigest())


def stream(data,*,route108=False,burst=False,voice199=False):
    sizes=(640,)*12
    if voice199:
        from check199_profile import Prompt,confirm
        assert not route108 and not burst
        confirm(data)
        sizes=Prompt.sizes
    elif burst:
        from check150_burst import SIZES,INTERVAL
        if route108:
            assert data['variant136']=='View'
        else:
            assert data['variant136'] in ('Burst','Last','Bound','Wide','Slice','Front','Lead')
        peer=data['external']
        sizes=SIZES if data['variant136'] in ('Burst','Front','Lead') else SIZES[::-1]
        assert tuple(peer['payload_bytes'])==sizes and peer['sent']==len(SIZES)==12
        assert peer['min_interval_ticks']==INTERVAL
        ticks=[t for t,_ in peer['prompt']]
        assert all(b-a>=INTERVAL for a,b in zip(ticks,ticks[1:]))
    else:
        assert 'payload_bytes' not in data['external']
    video=42 if route108 else 30
    wire=data['endpoint']
    assert not wire['pending'] and len(wire['acked'])==video+12
    sent=[e for e in data['ledger'] if e[1]=='tx' and e[3] in (0,1)]
    acks=[e for e in data['ledger'] if e[1]=='rx' and e[3]==0x8004]
    assert len(sent)==len(acks)==video+12 and not any(e[2]==4 for e in data['ledger'])
    prev=0
    for item,tx in zip(sorted(wire['acked'],key=lambda x:x['fragments'][0]['start']),sent,strict=True):
        intervals(item)
        assert item['queued'][0]==tx[0] and tx[2:4]==[item['channel'],0] and item['code']==0
        assert item['fragments'][0]['start']>=prev
        prev=item['fragments'][-1]['stop']
    assert prev<=wire['consumed']
    for item,rx in zip(wire['acked'],acks,strict=True):
        assert item['ack'][0]==rx[0] and item['channel']==rx[2]
    for ch,count,session in [(3,video,35),(6,12,45)]:
        seq=[r for r in data['ledger'] if r[2]==ch]
        assert seq.pop(0)[1:]==['tx',ch,0x8001,4]
        if ch==6:
            assert seq.pop()[1:]==['tx',6,0x8002,0]
        assert len(seq)==count*2
        for i,(tx,rx) in enumerate(zip(seq[::2],seq[1::2],strict=True)):
            assert tx[1:4]==['tx',ch,0] and rx[1:]==['rx',ch,0x8004,bytes([8,session,16,1]).hex()]
            assert tx[0]<=rx[0] and (tx[4]==8+sizes[i] if ch==6 else tx[4]>8)
    assert [r[0] for r in sent if r[2]==6]==[e[0] for e in data['external']['prompt']]
    return {str(ch):max(i['ack'][0]-i['queued'][0] for i in wire['acked'] if i['channel']==ch)
            for ch in (3,6)}


def audit(n,*,control=False,worker=False,waiting=False,route108=False,present109=False,controls114=False,guidance117=False,refill120=False,deep121=False,commit123=False,prime125=False,scan127=False,serial128=False,queue132=False,nine135=False,extra=''):
    from check136_profiles import validate
    panel=extra in ('Panel','TenPanel','View')
    if panel:
        if not (route108 and controls114 and waiting and present109 and worker=='Worker'
                and guidance117 and queue132 and nine135 is (extra=='Panel') and not control):
            raise ValueError('requires the whole PC63 route and lease profile')
    else:validate(extra,queue132,nine135)
    if nine135 and not queue132:raise ValueError('requires queue depth trial')
    if queue132 and not serial128:raise ValueError('requires serial ownership')
    if serial128 and not scan127:
        raise ValueError('requires the measured serial output trial')
    if scan127 and not prime125:
        raise ValueError('requires serial guidance trial')
    if prime125 and not commit123:
        raise ValueError("requires ordered guidance")
    if commit123 and not deep121:
        raise ValueError('requires the isolated deep guidance profile')
    if deep121 and not refill120:
        raise ValueError('deep trial requires isolated refill')
    if refill120 and not guidance117:
        raise ValueError('isolated guidance output required')
    from check104_external import TAG,verify
    from check100_trace import ROOT,TRACE
    from check89_navikey import HEADER
    from PIL import Image
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('numbered completed trial required')
    if control and (worker or waiting):
        raise ValueError('separate worker and load control')
    if worker and worker not in ('Worker','Packed'):
        raise ValueError('unknown worker')
    if guidance117 and not (waiting and present109 and worker=='Worker' and (panel or not route108)):
        raise ValueError('dedicated output requires the closed video worker')
    if controls114 and not route108:
        raise ValueError('external settings require the full parked route')
    if route108:
        if not panel:assert not (control or worker or waiting or present109)
        from check108_route import verify_route,EXPECTED
        if controls114:
            from check114_external import PREFIX,verify_route,renderer
            expected=renderer.FRESH[1]
            if panel:
                from check136_profiles import PANEL142,PANEL145,PANEL159
                from build92_rows import PRESENT109
                folder=ROOT/((PANEL159 if extra=='View' else PANEL142 if nine135 else PANEL145)+n)
            else:folder=ROOT/(PREFIX+n)
        else:
            expected=EXPECTED['paired']
            folder=ROOT/(TAG+'Route'+n)
    elif present109:
        assert waiting and worker in (False,'Worker','Packed') and not control
        from build92_rows import PRESENT109
        suffix='VoiceRefillDeep' if deep121 else 'VoiceRefill' if refill120 else 'Voice' if guidance117 else ''
        folder=ROOT/(TAG+'WaitPresent'+(worker or '')+suffix+('CommitPrimeScanSerialQueueNine' if nine135 else 'CommitPrimeScanSerialQueue' if queue132 else 'CommitPrimeScanSerial' if serial128 else 'CommitPrimeScan' if scan127 else 'CommitPrime' if prime125 else 'Commit' if commit123 else '')+extra+n)
    else:
        folder=ROOT/(TAG+('Wait' if waiting else '')+('Control' if control else worker or '')+n)
    data=json.loads((folder/'closed89.json').read_bytes())
    assert data.get('refill120',False) is refill120
    assert data.get('deep121',False) is deep121
    assert data.get('commit123',False) is commit123
    assert data.get('prime125',False) is prime125
    assert data.get('scan127',False) is scan127
    assert data.get('serial128',False) is serial128
    assert data.get('queue132',False) is queue132
    assert data.get('nine135',False) is nine135
    assert data.get('variant136','')==extra
    if extra in ('Lease','Ten','Fair','Recycle','Look','Burst','Last','Bound','Wide','Slice','Front','Lead') or panel:
        proof=data['renderer']['lease141']
        assert proof['preserved']==505 and proof['dll_bytes']==(268800 if extra in ('Fair','Recycle','Look','Slice','Lead','View') else 268288)
        assert sum(n for _,n in proof['usb'])==(525 if extra in ('Fair','Recycle','Look','Slice','Lead','View') else 524)
        assert sum(n for _,n in proof['media'])==proof['media_clusters']==(78216449+511)//512
    else:assert 'lease141' not in data['renderer']
    if route108:
        verify_route(data)
    else:
        verify(data,control=control)
    if present109:
        assert data['present109']==PRESENT109 and data['cleanup_timeout'] is False
    if waiting:
        assert data['idle_requests']>0 and data['pending_at_exit']==0
    else:
        assert 'idle_requests' not in data
    if worker:
        assert data['worker105']==1 and data.get('worker_profile','Worker')==worker
        trace=(folder/'test.serial.log').read_bytes()
        assert trace.count(b'i30 one-slot GDI video worker started.')==1
        assert b'i30 video worker unavailable' not in trace
    else:
        assert 'worker105' not in data
    assert data['renderer']['trial']==(expected if route108 else TRACE[1]) and data['renderer']['physical'] is False
    assert data['kind']=='retire' and data['guest_version'] and data['ack'][0]['keyframe']
    assert sha256((folder/'stages64.bin').read_bytes()).hexdigest()==data['stage_sha']
    clock=json.loads((folder/'clock89.json').read_bytes())
    assert clock['discovery'] and not clock['terminal_time_error']
    ((ticks,utc),)=clock['elapsed_utc_ms']
    assert abs(ticks-utc)<=2000
    for e in data['navi']['events']:
        with Image.open(folder/('nav-'+e['name']+'.png')) as pic:
            assert pic.size==(800,480) and pic.mode=='RGB'
            assert sha256(HEADER+pic.tobytes()).hexdigest()==e['image']
    credits=stream(data,route108=route108,burst=extra in ('Burst','Last','Bound','Wide','Slice','Front','Lead','View'))
    raw=(folder/'pilot44100.pcm').read_bytes()
    assert data['wave_pcm']==[[44100,len(raw),sha256(raw).hexdigest()]]
    assert sum(n for _,op,hz,n in data['wave'] if op==9 and hz==44100)==len(raw)
    assert data['wave'][-1][1:]==[6,44100,0] and data['wave'][-2][1:]==[12,44100,0]
    bus=(folder/'bus44100.pcm').read_bytes()
    assert sha256(bus).hexdigest()==data['bus']['sha256']
    sink=data['capture']
    if guidance117:
        assert data['guidance117']==[[1,44100,2,16]]
        assert sink['source']=='dma' and len(bus)==sink['dma_guidance_bytes']
        assert not sink.get('dma_media_bytes',0)
    else:
        assert sink['source']=='dma' and len(bus)==sink['dma_media_bytes']
    assert not any(sink.get(k) for k in ('padded_frames','dropped_source_frames','malformed_buffers','output_errors'))
    with wave.open(str(folder/'synthetic.wav'),'rb') as f:
        assert f.getparams()[:3]==(2,2,48000) and f.getcomptype()=='NONE'
        frames=f.getnframes()
        assert frames==sink['source_span_frames'] and 960<=frames<=48000*120
        output=f.readframes(frames)
        assert len(output)==frames*4
    delta=check_periods(sink,frames,guidance117=guidance117)
    packets=data['endpoint']['acked']
    blocks=[intervals(p)['ticks'] for p in packets if p['channel']==6]
    assert len(blocks)==12
    video_digest=sha256(b''.join(bytes.fromhex(e['h264_sha256']) for e in data['ack'])).hexdigest()
    concurrent=[p for p in packets if p['channel']==3 and
                data['external']['prompt'][0][0]<=p['ack'][0]<data['external']['decisions'][-1][2]]
    assert (len(concurrent)==0 if control else len(concurrent)>0)
    return dict(peer=data['external'],discovery_ms=[ticks,utc],channels=data['advertised'],
                video_au_digest=video_digest,video_during_prompt_and_tail=len(concurrent),
                clock_hz=32768,guide_intervals=blocks,
                guide=data['guide'],video=data['video'],goodbye=data['goodbye'],
                max_ack_ticks=credits,phase_loss=delta,waveout=tone(raw,44100),
                dma=tone(bus,44100),post_dma=tone(output,48000))


if __name__=='__main__':
    n,=sys.argv[1:]
    active=audit(n)
    print(json.dumps(active,indent=2))
