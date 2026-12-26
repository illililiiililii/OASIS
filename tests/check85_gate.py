"""Prove a blocked .061 slot contact or verify both complete stock actions."""
from pathlib import Path
import sys
from check84_guidance import check


def trace(log, n, blocked):
    events = [row.split() for row in log.splitlines()]
    def only(tag, step, pc):
        t, = (int(r[2]) for r in events if r[:2]==[tag,str(step)] and r[3]==pc)
        return t
    down,up = (only('contact84',n,k) for k in ('down','up'))
    def gate(step,pc,value):
        t, = (int(r[2]) for r in events if r[:2]==['gate85',str(step)] and r[3:]==[pc,value])
        return t
    begin = gate(n-1,'0x119d2c','10')
    period = gate(n-1,'0x119d5c','50')
    timer = gate(n-1,'0x119d60','1')
    test = gate(n,'0xab9a8','10' if blocked else '0')
    edges = [(int(r[2]),int(r[4])) for r in events
             if r[:2]==['point85',str(n)] and r[5]=='0x89430']
    actions = [int(r[1]) for r in events if r[:1]==['stock80'] and r[-1]=='0x101718'
               and down<=int(r[1])<only('contact84',n+1,'down')]
    # Hardware contact UP may already be queued before the UI sees DOWN.
    # Enforce both clock domains and the exact downstream edge sequence.
    queued = [(int(r[1]),r[-3]) for r in events if r[:1]==['dispatch74'] and
              r[2]=='0xab8dc' and r[-2:]==['89','148'] and
              down<=int(r[1])<only('contact84',n+1,'down')]
    (d,dk),(u,uk)=queued
    if not (begin<=period<timer<down<up<=u and down<=d<=test<u and
            (dk,uk)==('0x201','0x202')):
        raise ValueError('tap or timer order')
    if blocked:
        reject = gate(n,'0xab9d0','9')
        release = min(
            int(r[2]) for r in events if r[:2]==['gate85',str(n)] and r[3:]==['0xab724','0'])
        if not test<reject<release<up or actions or [k for k,t in edges]!=[514]:
            raise ValueError('expected one rejected DOWN and no action')
    else:
        release = gate(n-1,'0xab724','0')
        if (not timer<release<down or len(actions)!=1 or [k for k,t in edges]!=[513,514]
                or not test<=edges[0][1]<=actions[0]<u<=edges[1][1]):
            raise ValueError('incomplete handoff')
    print(n,'released',release,'down',down,'test',test,'up',up,'native',edges,'action',actions)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    folder,path=map(Path,sys.argv[1:3])
    blocked=sys.argv[3:]==['--expect-rejection']
    log=path.read_text(encoding='utf-8-sig')
    if not blocked:
        check(folder,path)
    trace(log,15,False)
    trace(log,17,blocked)
