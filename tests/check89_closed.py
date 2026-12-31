"""Audit the virtual CE peer and bounded post-DMA sink. No handset or acoustic claim."""
from array import array
from hashlib import sha256
from math import cos,sin,tau
from pathlib import Path
from statistics import median
import json
import sys
import wave


def credits(journal,lengths):
    sessions={3:[35],4:[36,37],6:[45]}
    active={}
    flight={}
    totals={}
    tx={}
    last={}
    spans={}
    asc=False
    if isinstance(lengths,dict):
        assert set(lengths)=={36,37} and all(len(x)==33 for x in lengths.values())
    else:
        assert len(lengths)==33
    assert len(journal)==251
    assert sum(e[2]==0 for e in journal)==2
    credit=[]
    last_tick=0
    for tick,direction,ch,code,arg in journal:
        assert tick>=last_tick
        last_tick=tick
        if ch==0:
            assert direction=='rx' and (code,arg) in ((19,'08061000'),(16,''))
            continue
        assert ch in sessions
        if direction=='tx' and code==0x8001:
            assert ch not in active and sessions[ch] and arg==4
            session=active[ch]=sessions[ch].pop(0)
            credit.append(session)
            totals[session]=0
            tx[session]=[]
            last[session]=[]
            spans[session]=[tick]
            continue
        session=active[ch]
        if direction=='tx' and code==0x8002:
            assert ch not in flight and arg==0
            spans[session].append(tick)
            del active[ch]
        elif direction=='tx' and code in (0,1):
            assert ch not in flight
            if code==1:
                assert not asc and session==36 and arg==2 and not totals[session]
                asc=True
            else:
                if ch==4:
                    sizes=lengths[session] if isinstance(lengths,dict) else lengths
                    assert asc and totals[session]<len(sizes) and arg==sizes[totals[session]]+8
                elif ch==6:
                    assert arg==648
                else:
                    assert arg>8
                totals[session]+=1
                tx[session].append(tick)
            flight[ch]=(tick,code)
        else:
            assert direction=='rx' and code==0x8004 and arg==bytes([8,session,16,1]).hex()
            assert ch in flight
            start,message=flight.pop(ch)
            assert tick>=start
            if message==0:last[session].append(tick-start)
    assert credit==[35,45,36,37] and active=={3:35} and not flight
    assert asc and totals=={35:42,36:33,37:33,45:12}
    assert journal[0][1:]==['rx',0,19,'08061000'] and journal[-1][1:]==['rx',0,16,'']
    return {i:dict(start=spans[i][0],stop=spans[i][1] if i!=35 else None,
              units=totals[i],first=tx[i][0],last=tx[i][-1]+last[i][-1],
              ack_median_ticks=median(last[i]),ack_max_ticks=max(last[i]),
              longest_tx_interval=max(b-a for a,b in zip(tx[i],tx[i][1:])))
            for i in totals}


def spectral(path):
    with wave.open(str(path),'rb') as f:
        assert f.getparams()[:3]==(2,2,48000) and f.getcomptype()=='NONE'
        n=f.getnframes()
        assert 960<=n<=48000*120
        pcm=array('h',f.readframes(n))
    assert len(pcm)==2*n and sys.byteorder=='little'
    music,prompt=marked_windows(pcm,n)
    return dict(pcm_sha256=sha256(pcm).hexdigest(),frames=n,peak=max(map(abs,pcm)),
                blocks20=n//960,music=len(music),guide=len(prompt),coincident=len(set(music)&set(prompt)),
                first=music[0],last=music[-1],max_unmarked_ms=20*max(b-a-1 for a,b in zip(music,music[1:])))


def marked_windows(pcm,n):
    assert sys.byteorder=='little' and pcm.typecode=='h' and 2*n==len(pcm)
    # Synthetic left and right have different pitches. Require both and
    # a coherent mid channel at 1200 Hz (not leakage from a single side).
    N=960
    def reference(hz):
        return [complex(cos(tau*i*hz/48000),sin(tau*i*hz/48000))*
                (.5-.5*cos(tau*i/N))*4/N for i in range(N)]
    left,right,guide=map(reference,(441,885,1200))
    def level(x,ref):return sum(a*b for a,b in zip(x,ref,strict=True))
    music=[]
    prompt=[]
    for k in range(0,n-N+1,N):
        a,b=pcm[2*k:2*(k+N):2],pcm[2*k+1:2*(k+N):2]
        if min(abs(level(a,left)),abs(level(b,right)))>125:
            music.append(k//N)
        u,v=level(a,guide),level(b,guide)
        if min(abs(u),abs(v))>95 and abs(u+v)>1.8*max(abs(u),abs(v)):
            prompt.append(k//N)
    assert music and prompt,'missing marked music or prompt'
    return music,prompt


def check_periods(sink,frames,*,guidance117=False):
    periods=sink['dma_periods']
    assert periods and len(periods)<=64 and all(type(n) is int and n>=0 for n in periods)
    active,idle='dma_media_bytes','dma_guidance_bytes'
    if guidance117:
        active,idle=idle,active
    assert sum(periods)*4==sink[active]==sink['guest_bytes']
    assert not sink['queued_bytes'] and not sink.get(idle,0)
    assert not sink.get('reset_discard_bytes',0) and not sink['virtual_radio_selected']
    assert sum(n*160//147 for n in periods)==frames
    return sum(periods)*160//147-frames


def audit(tag):
    from check89_extent import ROOT
    from oasis50_compare import packets,wrap
    folder=ROOT/tag
    data=(folder/'closed89.json').read_bytes()
    r=json.loads(data)
    assert r['stop']=='guest_stopped' and r['kind'] in ('reference','packed','exact','phases','cell','wire','lead','plane','retire','yield','prime92','gap92','color92','uy92','uydirect92','drain92','inline90','fair90')
    assert r['advertised']==[1,2,3,4,5,6]
    for k in ('tls','guest_version','exit_seen','asc','media','restart','goodbye'):
        assert r[k] is True
    assert r['video']==r['frames']==len(r['ack'])==42 and r['audio_sent']==66 and r['guide']==12
    assert r['lcd']>0 and r['ack'][0]['keyframe']
    if 'pilot' in r:
        from check89_pilot import clips,pin
        probes={i:clips(i) for i in (36,37)}
        assert r['pilot']=={str(i):pin(a) for i,a in probes.items()}
        ledger=credits(r['ledger'],{i:list(map(len,a)) for i,a in probes.items()})
    else:
        ledger=credits(r['ledger'],[len(wrap(bytes(au))) for au in packets()])
    video=[e for e in r['ledger'] if e[2:4]==[3,0]]
    acknowledgments=[e for e in r['ledger'] if e[2:4]==[3,0x8004]]
    for tx,rx,obs in zip(video,acknowledgments,r['ack'],strict=True):
        assert obs['bytes']+8==tx[-1] and obs['guest_ticks']==rx[0]-tx[0]
        assert obs['ack_ms']>0 and len(bytes.fromhex(obs['h264_sha256']))==32
    assert all(sum(1 for t,d,c,op,arg in r['ledger'] if d=='tx' and c==3 and op==0
                   and lo<=t<=hi)>0 for lo,hi in [(ledger[i]['first'],ledger[i]['last']) for i in (36,37,45)])
    assert len(r['wave_pcm'])==1 and r['wave_pcm'][0][0]==44100
    wave_bytes=sum(n for _,op,rate,n in r['wave'] if op==9 and rate==44100)
    assert wave_bytes==r['wave_pcm'][0][1] and wave_bytes>0
    marks=spectral(folder/'synthetic.wav')
    assert r['wave'][-1][1:]==[6,44100,0] and r['wave'][-2][1:]==[12,44100,0]
    if r['kind'] in ('exact','phases','cell','wire','lead','plane','retire','yield','prime92','gap92','color92','uy92','uydirect92','drain92','inline90','fair90'):
        sink=r['capture']
        assert sink['source']=='dma' and sink['source_span_frames']==marks['frames']
        assert all(not sink.get(k) for k in ('padded_frames','dropped_source_frames','malformed_buffers','output_errors'))
        if r['kind'] in ('phases','cell','wire','lead','plane','retire','yield','prime92','gap92','color92','uy92','uydirect92','drain92','inline90','fair90'):
            marks['phase_loss']=check_periods(sink,marks['frames'])
        marks['capture']=sink
    if r['kind'] in ('wire','lead','plane','retire','yield','prime92','gap92','color92','uy92','uydirect92','drain92','inline90','fair90'):
        from check89_wire import summarize
        marks['wire']=summarize(r)
    return dict(tag=tag,kind=r['kind'],digest=sha256(data).hexdigest(),synthetic=True,physical=False,
                boot_and_session_seconds=r['elapsed'],cpu_ns=r['cpu_ns'],end=r['end'],
                stream=sha256(b''.join(bytes.fromhex(x['h264_sha256']) for x in r['ack'])).hexdigest(),
                video_ack_wall_ms_median=median(x['ack_ms'] for x in r['ack']),
                video_ack_wall_ms_max=max(x['ack_ms'] for x in r['ack']),
                wave_bytes=wave_bytes,markers=marks,sessions=ledger,
                goodbye=r['goodbye'],display_destroyed_and_listener_stopped=r['exit_seen'])


if __name__=='__main__':
    from check89_extent import OUT
    for tag in sys.argv[1:]:
        if not __debug__ or not tag.isalnum() or not tag.startswith('mtls89'):
            raise ValueError('isolated data only')
        proof=audit(tag)
        out=OUT/(tag+'.json')
        blob=(json.dumps(proof,indent=2)+'\n').encode()
        if out.exists():assert out.read_bytes()==blob
        else:
            with out.open('xb') as f:f.write(blob)
        print(tag,proof['markers'])
