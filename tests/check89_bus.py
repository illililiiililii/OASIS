"""Closed .061 lab only. Map 20 ms blocks across Windows CE, SDMA and file sink."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from check89_match import (reference, np, match, difference, ROOT, OUT, sha256, wave, sys, json)
from check89_mix import study
from i30_receiver.audio import MUSIC,Pcm,PcmConverter,pcm_bytes,samples


def converted(data,periods):
    if any(type(n)!=int or n<0 for n in periods) or sum(periods)*4!=len(data):
        raise ValueError('unbalanced DMA reset boundaries')
    x=0
    for n in periods:
        # Follow actual reset boundaries, not host mixer callbacks.
        c=PcmConverter(Pcm(44100,2),MUSIC)
        yield c.convert(data[x:x+4*n])
        x+=4*n


def event_log(events,periods):
    acc=[0]
    last=0
    part=None
    late=[]
    pending=[]
    for e in events:
        when,planned=e[:2]
        assert when>=last
        last=when
        if planned is None:
            assert len(e)==2 and acc[-1]
            part=None
            acc.append(0)
            continue
        _,_,base,ptr,off,count,ctl,link,irq,status=e
        assert count==2080 and off in (0,count) and when>=planned
        if not off:
            assert not part
            part=base,ptr+4*count
        else:
            assert part==(base,ptr)
            part=None
        if irq&status:pending.append(len(late))
        late.append(when-planned)
        acc[-1]+=count
    assert acc==periods and late
    return dict(count=len(late),max_late=max(late),pending_prior=pending,
                ticks_digest=sha256(json.dumps(events).encode()).hexdigest())


def probes():
    """Track complete mixer writes and the partial final tail separately."""
    t=np.arange(190)*160/147
    result=[]
    for session in (36,37):
        raw=reference(session,priming=True)
        assert len(raw)==35*960+192
        pos=np.arange(len(raw))
        for block in range(35):
            for j in (64,370,685):
                result.append(np.interp(t+960*block+j,pos,raw))
    return np.array(result)


def hits(pcm,templates):
    table=match(difference(pcm),templates,44100)
    assert len(table)==210
    order=[p for p,_,_ in table if p is not None]
    starts=[]
    for i in range(70):
        spans=table[i*3:i*3+3]
        starts.append([e[0] for e in spans])
    return dict(found=len(order),positions=starts,missing=[i for i,x in enumerate(starts) if None in x],
                duplicates=[i for i,(_,_,p) in enumerate(table) if p is not None],
                out_of_order=sum(a>=b for a,b in zip(order,order[1:])),
                minimum_score=min(t[1] for t in table))


def report(tag):
    if not __debug__ or not tag.isalnum() or not tag.startswith('mtls89p'):
        raise ValueError('invalid virtual peer')
    root=ROOT/tag
    base=study(tag)
    raw=(root/'closed89.json').read_bytes()
    r=json.loads(raw)
    assert sha256(raw).hexdigest()==base['trace']
    bus=(root/'bus44100.pcm').read_bytes()
    pcm=(root/'pilot44100.pcm').read_bytes()
    assert sha256(bus).hexdigest()==r['bus']['sha256']
    assert [44100,len(pcm),sha256(pcm).hexdigest()]==r['wave_pcm'][0]
    sink=r['capture']
    assert sink['dma_media_bytes']==len(bus) and not sink['stock_media_muted']
    events=event_log(r['bus']['events'],sink['dma_periods'])
    gain=sink['host_level']*(sink['stock_media_level']/35)
    predicted=b''.join(pcm_bytes(int(i*gain) for i in samples(chunk))
                       for chunk in converted(bus,sink['dma_periods']))
    with wave.open(str(root/'synthetic.wav'),'rb') as f:actual=f.readframes(f.getnframes())
    assert predicted==actual, (len(predicted),len(actual),sum(a!=b for a,b in zip(predicted,actual)))
    a=probes()
    result=dict(tag=tag,flow=base,bus_sha256=r['bus']['sha256'],sink_sha256=sha256(actual).hexdigest(),
                events=events,mcbsp_periods=sink['dma_periods'],driver=hits(pcm,a),bus=hits(bus,a))
    return result


if __name__=='__main__':
    for tag in sys.argv[1:]:
        r=report(tag)
        for k in ('driver','bus'):
            x=r[k]
            print(tag,k,x['found'],x['missing'],x['out_of_order'],x['duplicates'])
        file=OUT/(tag+'-bus.json')
        b=(json.dumps(r,indent=2)+'\n').encode()
        if file.exists():assert file.read_bytes()==b
        else:
            with file.open('xb') as f:f.write(b)
