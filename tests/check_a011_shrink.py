"""Search lossless size variants within the four observed allocation envelopes. No device access."""
from hashlib import sha256
import json
from check_a011_cursor_order import (trial,return_inputs,eligible,join,allocate,span,
                                     TARGET)
from check_a011_repeat_rear import DOC,suffix

PIN='686184cfdff67df6a2ecba7525a9b2fb071a318bd8e1870864385cdb0938d41f'


def load():
    data=(DOC/'a011-r13-fitted-pool.json').read_bytes().replace(b'\r\n',b'\n')
    if not __debug__ or sha256(data).hexdigest()!=PIN:raise ValueError('R13 geometry only')
    d=json.loads(data)
    raw,pos,prior=d['original']
    d['original']=list(map(tuple,raw)),pos,{k:list(map(tuple,v)) for k,v in prior.items()}
    for i,m in enumerate(d['models']):
        if i:m['pool']=list(map(tuple,m['pool']))
        m['observed']={k:list(map(tuple,v)) for k,v in m['observed'].items()}
    return d


def start(d,i,layout):
    if i==0:return d['original']
    if any(a<=1509<a+n for chain in layout.values() for a,n in chain):return None
    return return_inputs(d['models'][i]['pool'],layout,d['undo'])


def compatible(i,name,chain,counts):
    if len(chain)>counts[name]:return False
    if name!=TARGET:return True
    if not i%2:return len(span(chain,184,1684))==1
    return chain[-1][1]>=152767-119217 and sum(n for _,n in chain)==152767


def options(inputs,tree,sizes,counts,i):
    """Prefix pruning only. The original simulator rechecks every selected leaf."""
    if inputs is None:return
    free,cursor,prior=inputs
    layout={}
    def descend(todo,available,pos):
        if not todo:
            yield layout.copy()
            return
        for p,next_items in todo.items():
            usable=join(available+prior.get(p,[]))
            if sum(b-a for a,b in usable)<sizes[p]:continue
            left,nxt,chain=allocate(usable,pos,sizes[p])
            if not compatible(i,p,chain,counts):continue
            layout[p]=chain
            yield from descend(next_items,left,nxt)
            del layout[p]
    yield from descend(tree,free,cursor)


def tree(paths):
    root={}
    for path in paths:
        t=root
        for p in path:t=t.setdefault(p,{})
    return root


def screen(d,n):
    if not __debug__ or type(n)!=int or not 1685<=n<=152767:raise ValueError('unexpected size')
    existing={p:range(c) for p,c in d['existing'].items()}
    up=d['up']|{TARGET:n}
    down=d['down']
    forward,margin=eligible(existing,up,d['order'])
    installed=existing|{p:range(c) for p,c in up.items()}
    back,reserve=eligible(installed,down,d['undo'])
    if margin<4250 or reserve<4275:return None
    caps=[{p:len(c) for p,c in m['observed'].items()} for m in d['models']]
    counts=[0]*4
    second=tree(back)
    for a in options(start(d,0,None),tree(forward),up,caps[0],0):
        counts[0]+=1
        for b in options(start(d,1,a),second,down,caps[1],1):
            counts[1]+=1
            for c in options(start(d,2,b),tree([a]),up,caps[2],2):
                counts[2]+=1
                for e in options(start(d,3,c),tree([b]),down,caps[3],3):
                    counts[3]+=1
                    seq=[a,b,c,e]
                    for i,x in enumerate(seq):
                        assert trial(*start(d,i,seq[i-1]),down if i%2 else up,list(x))==x
                    assert all(not suffix(x[TARGET],k)[1] for x in (b,e) for k in (119217,131558))
                    return dict(steps=counts,first_feasible=seq,full_search=False)
    return dict(steps=counts,first_feasible=None,full_search=True)


def compact(limits=(10,18,28,56)):
    from struct import pack_into,unpack_from
    from check89_artsize import pair
    from oasis89_native_gcf import native,unpack,PROTECTED,index_layout
    from oasis91_rear import PRIORITY,candidate
    from oasis92_notice import opaque
    from check_a011_camera import enhanced_media,R13
    stock,theme=pair()
    packed,records=native(stock,theme)
    r13=enhanced_media(R13)
    assert r13==opaque(candidate(theme))
    ix,count,head,shots=index_layout(r13)
    assert count==675 and PRIORITY[:3]==(178,177,674)
    def item(blob,i):
        a=head+unpack_from('<I',blob,ix+20*i+16)[0]
        return a,blob[a:a+7+unpack_from('<I',blob,a+3)[0]]
    allowed=set(records)-set(PRIORITY)-PROTECTED
    savings={i:len(item(r13,i)[1])-records[i][1] for i in allowed}
    assert min(savings.values())>0
    order=sorted(range(count),key=lambda i:item(r13,i)[0])
    assert tuple(order[:len(PRIORITY)])==PRIORITY
    # A small set of the largest savings outside the entire pinned working set.
    ranked=sorted(savings,key=lambda i:(-savings[i],i))
    for limit in limits:
        if not 0<limit<=len(ranked):raise ValueError('invalid count')
        ids=ranked[:limit]
        out=bytearray(r13[:head])
        for i in order:
            a,raw=item(r13,i)
            if i in PRIORITY:assert len(out)==a
            if i in ids:
                b,n=records[i]
                raw=packed[b:b+n]
            pack_into('<I',out,ix+20*i+16,len(out)-head)
            out.extend(raw)
        assert len(out)==len(r13)-sum(savings[i] for i in ids)
        assert index_layout(out)==(ix,count,head,shots)
        for i in order:
            _,blob=item(out,i)
            if i in ids:blob=unpack(blob)
            assert blob==item(r13,i)[1]
        yield dict(records=ids,bytes=len(out),clusters=(len(out)+511)//512,sha256=sha256(out).hexdigest())


def control(d):
    ref=None
    for i,m in enumerate(d['models']):
        inputs=start(d,i,ref)
        ref=trial(*inputs,d['down'] if i%2 else d['up'],d['undo'] if i%2 else d['order'])
        assert ref==m['observed']
    return [len(m['observed']) for m in d['models']]


if __name__=='__main__':
    import sys
    if sys.argv[1:]:raise ValueError('fixed memory trials only')
    d=load()
    base=control(d)
    rows=[]
    for v in compact():
        v['screen']=screen(d,v['clusters'])
        rows.append(v)
    print(json.dumps(dict(physical=False,installed=False,release=False,version=d['version'],
                     pools=PIN,matched=base,unchanged_prefix=86,decoded_equal=675,
                     offsets=[119217,131558],trials=rows),indent=2))
