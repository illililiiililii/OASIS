"""Offline AV99 data ordering with independent verification of every relocated stream."""
from hashlib import sha256
import json
from check99_startup import (DOC,trace,cost,make,PIN,PIN99,MAX,BLOCK,KEEP,REF,verify,build,xor)


def reorder(base,data,rows,order):
    # Place the shared anchor before its delta. Leave the picture index untouched.
    hot = []
    for i in order:
        if i in base.pictures:
            _,n,_,_,first = base.pictures[i]
            for row in range(first,first+(n+MAX-1)//MAX):
                kind = rows[row][2]
                if kind >= REF:
                    hot.append((kind-REF)//2)
                hot.append(row)
    out = bytearray(data[:base.start])
    offsets = {}
    for row in hot+list(range(len(rows))):
        p,length,op = rows[row]
        if op == KEEP:
            continue
        if p not in offsets:
            offsets[p] = len(out)-base.start
            out.extend(data[base.start+p:base.start+p+length])
        pos = offsets[p]
        BLOCK.pack_into(out,base.index+BLOCK.size*row,pos,length,op)
    assert len(out) == len(data)
    return bytes(out)


def run():
    if not __debug__:
        raise ValueError('offline verification required')
    old = json.loads((DOC/'rear98-screens.json').read_bytes())
    early,rear = trace('Enhanced',old['old'])
    assert trace('Media',old['media']) == (early,rear)
    before,after,base = make()
    assert sha256(base.data).hexdigest() == PIN and len(before) == len(after)
    packed = build(base,xor)
    rows = verify(packed,PIN99,base)
    out = reorder(base,packed,rows,early)
    pin = sha256(out).hexdigest()
    assert pin != PIN99
    new = verify(out,pin,base)
    for (a,l,op),(b,n,k) in zip(rows,new,strict=True):
        assert (l,op) == (n,k)
        assert packed[base.start+a:base.start+a+l] == out[base.start+b:base.start+b+n]
    report = json.loads((DOC/'rear99-startup.json').read_bytes())['profiles']['linked']
    raw = cost(early,base,rows)
    assert raw == report['consent'] and cost(rear,base,new) == report['rear']
    candidate = cost(early,base,new)
    assert candidate['unique_payload_sectors'] < raw['unique_payload_sectors']
    assert dict(candidate,unique_payload_sectors=raw['unique_payload_sectors']) == raw
    return dict(physical=False,replay_only=True,pack_bytes=len(out),digest=pin,
                checked_rows=len(rows),original=raw,candidate=candidate)


if __name__ == '__main__':
    print(json.dumps(run(),indent=2))
