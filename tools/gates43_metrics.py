"""Reduce synthetic flow rows and the saved, content-free A009 receive trace."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys


def tail(path):
    raw=path.read_bytes()
    transitions=[]
    samples=[]
    pts=[]
    for line in raw.decode('utf-8').splitlines():
        if line.startswith('rxmeta '):
            _,t,ch,code,n,wall,read=line.split()
            t=int(t)
            if 18488014<=t<=20173236:
                if t==20173236:
                    assert (ch,code)==('4','32770')
                else:
                    assert (ch,code,n)==('4','0','8202')
                samples.append((t,float(wall),int(read)))
        if line.startswith('pts-step ') and 18488014<t<=20172709:
            pts.append((t,int(line.split()[1])))
        if line.startswith('issued phone '):
            transitions.append(int(line.split()[2]))
    assert len(pts)==404 and len(samples)==406 and len(transitions)==3
    assert all(y[2]-x[2]==8235 for x,y in zip(samples,samples[1:-1]))
    yield_tick=19647617
    after=[delta for t,delta in pts if t>yield_tick]
    return dict(sha256=sha256(raw).hexdigest(),phone_ticks=transitions,
                samples_without_stop=len(samples)-1,pts_deltas=len(pts),
                pts_sum=sum(v for _,v in pts),pts_median=median(v for _,v in pts),
                pts_steps_ge_80000=sum(v>=80000 for _,v in pts),
                after_yield=dict(packets=len(after),pts_sum=sum(after),pts_median=median(after)),
                stop_tick=samples[-1][0],yield_to_stop_guest_s=(samples[-1][0]-yield_tick)/32768,
                host_s=samples[-2][1]-samples[0][1],guest_s=(samples[-2][0]-samples[0][0])/32768)


def flow(path):
    rows=json.loads(path.read_bytes())
    rate=float(path.stem)
    pcm=[r for r in rows if r[1:3]==[4,0]]
    assert [r[3] for r in pcm]==list(range(1,len(pcm)+1))
    assert rows[-2][1:3]==[4,32770] and rows[-1][1:3]==[0,12]
    assert not any(r[1:3]==[4,32772] for r in rows)
    info=dict(rate=rate or 'unpaced',packets=len(pcm),reads=rows[-1][6],
              host_s=rows[-1][4],model_ms=rows[-1][5],stop_to_pong_ms=round(1000*(rows[-1][4]-rows[-2][4]),3),
              focus_replies=sum(r[1:4]==[0,19,3] for r in rows))
    if rate:
        data,ack=[r for r in rows if r[1]==3 and r[2] in (0,32772)]
        info.update(video_ack_ms=round(1000*(ack[4]-data[4]),3),
                    worst_send_lateness_ms=round(max(r[4]-(r[3]-1)*8192/192000/rate for r in pcm)*1000,3))
    elif len(pcm)==12:
        diff=[y[-1]-x[-1] for x,y in zip(pcm,pcm[1:])]
        assert min(diff)>0
        info.update(median_arm_slots=median(diff),instrumented_slots_s=round(sum(diff)/(pcm[-1][4]-pcm[0][4])))
    else:
        assert len(pcm)==405 and not any(r[1:3]==[3,0] for r in rows)
        info['bytes_s']=round(len(pcm)*8192/rows[-1][4])
    return info


if __name__=='__main__':
    if not __debug__ or len(sys.argv)<3:raise ValueError('soak42.log and flow JSON files')
    print(json.dumps(dict(saved=tail(Path(sys.argv[1])),synthetic=[flow(Path(p)) for p in sys.argv[2:]]),indent=2))
