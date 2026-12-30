"""Pair each WaveOut request to exactly one stage. No replay, no clock adjustment."""
from hashlib import sha256
import json
import sys
from check199_capture import ROOT,ROW,audit,tag_for
from check199_landmarks import review


def attribute(steps,depth):
    assert steps and len(steps)%3==0
    accepted=[]
    failed=[]
    next_slot=0
    pending=None
    counts=dict(before_copy=0,after_copy=0,driver=0)
    last=0
    for begin,detail,end in zip(steps[::3],steps[1::3],steps[2::3],strict=True):
        t,kind,x,n=begin
        u,where,i,rc=detail
        v,post,status,b=end
        assert last<=t<=u<=v and (kind,x,post,n)==(72,0,73,b)
        assert where in (202,203,204) and status==rc and rc in (0,33)
        assert i==next_slot and n in (3840,768)
        if pending is not None:assert pending==(i,n)
        if rc:
            reason={202:'before_copy',203:'after_copy',204:'driver'}[where]
            counts[reason]+=1
            failed.append((len(accepted),reason,u))
            pending=(i,n)
        else:
            assert where==204
            accepted.append((v,n))
            next_slot=(next_slot+1)%depth
            pending=None
        last=v
    assert pending is None and [n for _,n in accepted]==[3840,3840,3840,768]*12
    gaps=[]
    for j,((a,_),(b,_)) in enumerate(zip(accepted,accepted[1:]),1):
        if b-a<1639:continue
        group=[(reason,t) for index,reason,t in failed if index==j]
        gaps.append(dict(after=j,ticks=b-a,first_busy_to_success=b-group[0][1] if group else None,
                         failures={k:sum(r==k for r,t in group) for k in counts}))
    return dict(headers=depth,submitted=len(accepted),failures=counts,gaps_over_50ms=gaps)


def report(profile,n,depth):
    assert {'TraceSlotsPacket':4,'TraceEightPacket':8,'TraceSixteenPacket':16}[profile]==depth
    root=ROOT/tag_for(profile,n)
    cap=json.loads((root/'closed89.json').read_bytes())
    row=audit(profile,n)
    raw=(root/'stages64.bin').read_bytes()
    assert sha256(raw).hexdigest()==cap['stage_sha']
    phases=[(t,k,v,b) for _,t,k,ch,v,b,_,_ in ROW.iter_unpack(raw) if ch==4 and k in (72,73,202,203,204)]
    detail=attribute(phases,depth)
    assert sum(detail['failures'].values())==row['writes']['rejected']
    assert row['writes']['accepted_bytes']==147456 and row['writes']['short']==12
    assert row['writes']['by_credit']==[i*12288 for i in range(1,13)]
    row['slots']=detail
    row['release']=[e for e in cap['wave'] if e[1]!=9]
    row['rejoin']=cap['external']['decisions'][-1][2]
    row['markers']={k:{a:v for a,v in r.items() if a not in ('positions','last')}
                    for k,r in review(profile,n).items()}
    row['tick_hz']=json.loads((root/'clock89.json').read_bytes())['tick_hz']
    assert row['tick_hz']==32768
    return row


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    print(json.dumps(report(sys.argv[1],sys.argv[2],int(sys.argv[3])),indent=2))
