"""Attribute guest time inside one closed display+guidance trial."""
from pathlib import Path
import json
import sys
from check126_latency import split,CANDIDATE,ROOT,ROW,compare

DOC=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'


def ms(ticks):return round(ticks*1000/32768,3)


def report(n,profile='scan'):
    from check136_profiles import PROFILES
    from check123_blocks import suffix
    extra=profile if profile in PROFILES else ''
    if not extra and profile not in ('scan','serial','queue','nine'):
        raise ValueError('unsupported profile')
    nine=PROFILES[extra][1] if extra else profile=='nine'
    queue=bool(extra) or profile=='queue' or nine
    serial=profile=='serial' or queue
    if serial:
        assert report('1')==json.loads((DOC/'wave127-scan.json').read_bytes())
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('numbered scalar evidence only')
    ref=compare('1',True)
    assert ref==json.loads((DOC/'wave125-prime.json').read_bytes())
    current=compare(n,True,True,serial,queue,nine,extra)
    assert current['reference']==ref['reference']
    name=CANDIDATE+suffix(True,True,serial,queue,nine,extra)+n
    guest=ROOT/name
    data=json.loads((guest/'closed89.json').read_bytes())
    result=current['candidate']
    costs=split(name,result)
    origin=result['signal']['peer']['prompt'][0][0]
    obs=[(t,op,ch,a,b) for _,t,op,ch,a,b,_,_ in ROW.iter_unpack((guest/'stages64.bin').read_bytes())]
    presents=[(t,op,a,b) for t,op,ch,a,b in obs if 128<=op<=131 and ch==3]
    calls=[]
    for t,op,a,b in presents:
        if op==130:
            assert not calls or len(calls[-1])==4
            calls.append([t])
        elif op==128:
            assert a==2 and len(calls[-1])==1
            calls[-1].append(t)
        elif op==129:
            assert a==2 and len(calls[-1])==2
            calls[-1].append(t)
        elif op==131:
            assert b==1 and len(calls[-1]) in (1,3)
            if len(calls[-1])==1:calls[-1].extend((t,t))
            calls[-1].append(t)
    assert len(calls)>=30 and all(len(r)==4 and r==sorted(r) for r in calls)
    assert sum(end>start for _,start,end,_ in calls)==30
    blocks=[p for p in data['endpoint']['acked'] if p['channel']==6]
    for cost,p in zip(costs,blocks,strict=True):
        q=p['queued'][0]
        ack=p['ack'][0]
        start=q+sum(cost['ticks'][:3])
        stop=start+cost['ticks'][3]
        assert q>=origin and ack-q==sum(cost['ticks'])
        states=[(t,a,b) for t,op,ch,a,b in obs if op==127 and ch==6 and start<=t<=stop]
        assert states and all(0<=a<=(9 if nine else 10 if queue else 8) for t,a,b in states)
        overlap=sum(max(0,min(stop,y)-max(start,x)) for _,x,y,_ in calls)
        worker=sum(max(0,min(stop,y)-max(start,x)) for x,_,_,y in calls)
        assert 0<=overlap<=worker<=stop-start
        cost.update(present_ms=ms(overlap),worker_return_ms=ms(worker),polls=len(states),
                    first_busy=states[0][1],last_busy=states[-1][1],
                    first_due_ms=states[0][2],last_due_ms=states[-1][2],
                    first_poll_ms=ms(states[0][0]-start),last_poll_ms=ms(states[-1][0]-start))
    return dict(physical=False,synthetic=True,hz=32768,relative_to_prompt=True,
                matched=30,present_calls=[[ms(t-origin) for t in row] for row in calls],
                blocks=costs,candidate=result)


if __name__=='__main__':
    print(json.dumps(report(*sys.argv[1:]),indent=2))
