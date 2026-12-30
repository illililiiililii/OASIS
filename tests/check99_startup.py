"""Replay measured GCF misses against immutable, in-memory resource descriptors."""
import json
from hashlib import sha256
from check96_acquisition import DOC, ROOT
from check98_fit import make, xor
from check99_atlas import PIN, PIN99, verify, build, MAX, BLOCK, KEEP, REF, PROTECTED


def trace(name,control):
    key = 'Matched96A010'+name+'26'
    source = (ROOT/('rear96'+key)/('compare89sync'+key)/'gc89.json').read_bytes()
    assert sha256(source).hexdigest() == control['loader']
    record = json.loads((DOC/('rear96'+key+'.json')).read_bytes())
    assert record['key'] == key and not record['physical']
    contact,_,rear,clear = [e[2] for e in record['inputs'][:4]]
    log = json.loads(source)
    assert log['bound'] and not log['active'] and not log['skipped']
    assert log['events'][0][0] == 'bind'
    early,reverse = [],[]
    for i,kind,a,mid,b,rc in log['events'][1:]:
        assert kind == 1 and not rc and a<=b and not (a<rear<b or a<clear<b)
        if mid and a<contact:
            early.append(i)
        if rear<=a<clear:
            reverse.append(i)
    assert early == control['before_consent']['ids'] and len(early) == 72
    assert reverse == [178,177,674] and set(reverse) <= PROTECTED
    return early,reverse


def cost(ids,base,rows):
    pages = set()
    calls = size = raw = linked = copies = hits = 0
    for i in ids:
        if i not in base.pictures:
            continue
        hits += 1
        _,n,_,_,first = base.pictures[i]
        for j,pos in enumerate(range(0,n,MAX)):
            k = first+j
            op = rows[k][2]
            if op == KEEP:
                continue
            target = min(MAX,n-pos)
            requests = [k]
            if op>=REF:
                linked += 1
                copies += target
                requests.append((op-REF)//2)
            for idx in requests:
                offset,length,_ = rows[idx]
                first_byte = base.start+offset
                pages.update(range(first_byte//512,(first_byte+length-1)//512+1))
                size += length
                raw += target
                calls += 1
    return dict(requests=len(ids),matched=hits,streams=calls,decoded_bytes=raw,
                stream_bytes=size,unique_payload_sectors=len(pages),links=linked,extra_xor=copies)


def run():
    if not __debug__:
        raise ValueError('checked replay required')
    old = json.loads((DOC/'rear98-screens.json').read_bytes())
    early,rear = trace('Enhanced',old['old'])
    assert (early,rear) == trace('Media',old['media'])
    _,_,base = make()
    assert sha256(base.data).hexdigest() == PIN
    linked = build(base,xor)
    groups = dict(original=list(BLOCK.iter_unpack(base.data[base.index:base.start])),
                  linked=verify(linked,PIN99,base))
    report = {}
    for key,table in groups.items():
        report[key] = dict(consent=cost(early,base,table),rear=cost(rear,base,table))
        assert not report[key]['rear']['matched']
    return dict(physical=False,replay_only=True,reverse_ids=rear,profiles=report)


if __name__ == '__main__':
    print(json.dumps(run(),indent=2))
