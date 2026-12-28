"""Correlate every failed virtual IRQ and store with its independent DDI record."""
import json
from hashlib import sha256
from pathlib import Path
from check89_extent import ROOT,OUT


def audit(tag):
    p=ROOT/tag
    assert not (p/'completion89.json').exists()
    data=(p/'stall89.json').read_bytes()
    log=json.loads(data)
    events=log['events']
    # Without a per-instruction hook Unicorn reports the start of this TB.
    # With the IST probe the MMIO store has its own PC. Do not mix modes.
    pc='0xc08820f4' if (p/'ist89.json').exists() else '0xc08820f0'
    ddi=list(map(json.loads,(p/'ddi76.jsonl').read_bytes().splitlines()))
    wire=[e for e in ddi if e['op'] in ('pcr','address','store','irq-clear')]
    for item,e in zip(events,wire,strict=True):
        assert item[:4]==[e['tick'],e['op'],e['frames'],e['irq']]
        if e['op']=='store':
            assert e['status']==256 and item[7]
        if e['op']=='irq-clear':
            assert not e['status'] and not item[7] and item[9]==pc
            assert item[3]==item[6]
    stores=[x for x in events if x[1]=='store']
    acks=[x for x in events if x[1]=='irq-clear']
    assert [x[2] for x in stores]==list(range(1,len(stores)+1))
    assert [x[3] for x in acks]==list(range(1,len(acks)+1))
    spans=[(a,b) for a,b in zip(acks,acks[1:]) if a[2]+1!=b[2]]
    (left,right),=spans
    first,*blocked=stores[left[2]:right[2]]
    assert first[4] and first[6]==left[3] and blocked
    assert len(blocked)==len(stores)-len(acks)
    assert all(not s[4] and s[5] is None and s[6]==right[3] and s[7] and s[3]==left[3] for s in blocked)
    assert all(s[2]<right[2] or s[3]==s[2]-1-len(blocked) for s in stores[right[2]:])
    rows=list(map(json.loads,(p/'rear86.jsonl').read_bytes().splitlines()))
    clear,=[e['ticks'] for e in rows if e['event']=='clear']
    assert clear<left[0]<right[0]<ddi[-4]['tick']
    assert not ddi[-4]['on'] and ddi[-4]['frames']==len(stores) and ddi[-4]['irq']==len(acks)
    result=dict(tag=tag,trace_sha256=sha256(data).hexdigest(),status='FAIL',stores=len(stores),
                W1C=len(acks),IRQ24=right[6],gap=[left[2],right[2]],gap_ticks=right[0]-left[0],
                before_gap_after_clear=left[0]-clear,after_gap_until_off=ddi[-4]['tick']-right[0],
                trigger=first[2],blocked=len(blocked),CPSR_I_at_blocked_stores=sum(bool(x[8]&128) for x in blocked))
    if (p/'ist89.json').exists():
        calls=json.loads((p/'ist89.json').read_bytes())
        inside=[(tick-first[0],hex(pc),frame,done,n,rv) for tick,pc,frame,done,n,rv in calls
                if left[0]<=tick<=right[0]+100]
        assert inside and any(x[1]=='0x20f4' and x[2]==right[2] for x in inside)
        result.update(IST=inside)
    return result


if __name__=='__main__':
    import sys
    for name in sys.argv[1:]:
        if not __debug__ or not name.isalnum() or not name.startswith('compare89'):
            raise ValueError('new local evidence required')
        result=audit(name)
        print(result,flush=True)
        target=OUT/(name+'-irq.json')
        blob=(json.dumps(result,indent=2)+'\n').encode()
        if target.exists():assert target.read_bytes()==blob
        else:
            with target.open('xb') as f:f.write(blob)
