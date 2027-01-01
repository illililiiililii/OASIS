"""Vary only BT atlas size in RAM. Keep both R14 orders, capacities and extent limits fixed."""
from hashlib import sha256
import json
from struct import pack, pack_into, unpack_from
import sys
import zlib

from check_a011_shrink import load, control, start, trial, TARGET, compatible
from check_a011_r14_keep_rb import BT, LIMIT, unpack, index_layout
from check_a011_repeat_rear import suffix
from check_a011_pair import R14, read, folder, selection, sizes, budget, OWNED, app_files
from check_a011_readback import record


def allocation(d, caps, clusters):
    up = d['up'] | {BT:clusters}
    present = d['existing'] | up
    retained = {p:v for p,v in present.items() if p not in OWNED}
    if (budget(d['existing'],up)['margin'] < 4250 or
            budget(retained,d['down'])['margin'] < 4275):
        return
    prev = None
    tail, excess = [], []
    for i in range(4):
        inputs = start(d,i,prev)
        if inputs is None:
            return
        prev = trial(*inputs, d['down'] if i%2 else up, d['undo'] if i%2 else d['order'])
        if not prev:
            return
        for name, chain in prev.items():
            if len(chain)>caps[i][name]:
                excess.append([i+1,name,len(chain),caps[i][name]])
        if i%2:
            tail.append(len(suffix(prev[TARGET],131558 if i==1 else 119217)[1]))
        elif not compatible(i,TARGET,prev[TARGET],caps[i]):
            return
    return dict(clusters=clusters, extra_extents=excess, predicted_fat_reads=tail)


def candidates(data):
    ix,n,h,shots = index_layout(data)
    assert n == 257
    def image(blob,i):
        a = h+unpack_from('<I',blob,ix+i*20+16)[0]
        end = a+7+unpack_from('<I',blob,a+3)[0]
        assert h<=a<end<=len(blob)
        return a,blob[a:end]
    offsets = [image(data,i)[0] for i in range(n)]
    source = dict(sorted(image(data,i) for i in range(n)))
    compressed = {}
    pos = h
    for a,item in source.items():
        assert pos == a and item[:3]==b'RC\x01' and item[11:13]==b'BM'
        pos += len(item)
        if len(item)>LIMIT+11:
            continue
        payload = zlib.compress(item[11:],6)
        if len(payload)+11 < len(item):
            compressed[a] = b'RC\x08'+pack('<I',len(payload)+4)+item[7:11]+payload
            assert unpack(compressed[a]) == item
    assert pos == len(data) and len(compressed)==247
    def build(selected):
        dst = bytearray(data[:h])
        at = {}
        for a,item in source.items():
            at[a] = len(dst)
            dst.extend(compressed[a] if a in selected else item)
        for i,a in enumerate(offsets):
            pack_into('<I',dst,ix+20*i+16,at[a]-h)
        assert index_layout(dst)==(ix,n,h,shots)
        for i,a in enumerate(offsets):
            b,raw = image(dst,i)
            assert b==at[a] and (unpack(raw) if raw[:3]==b'RC\x08' else raw)==source[a]
        return len(dst),sha256(dst).hexdigest()
    saved = {a:len(source[a])-len(block) for a,block in compressed.items()}
    choices = {}
    for order in (list(saved),sorted(saved,key=saved.get),sorted(saved,key=saved.get,reverse=True)):
        left = len(data)
        for i,a in enumerate(order):
            left -= saved[a]
            choices.setdefault((left+511)//512,order[:i+1])
    return choices, build


def check():
    if not __debug__ or sys.argv[1:]:
        raise ValueError('fixed R14 RAM study only')
    d = load()
    assert control(d)==[18,12,18,12]
    item = record('enhanced',R14)
    up = read(folder('enhanced',R14)/'USB/GD13MY',tuple(item['archive']))
    _,roots,_,archives,_ = selection(True)
    back = read(roots[1]/'USB/GD13MY',archives[1])
    for pair,side,order in ((up,'up','order'),(back,'down','undo')):
        assert sizes(pair)==d[side] and list(sizes(pair))==d[order]
    data = next(v for k,v in app_files(*up) if k.casefold()==BT)
    caps = [{p:len(c) for p,c in row['observed'].items()} for row in d['models']]
    baseline = allocation(d,caps,d['up'][BT])
    assert baseline['predicted_fat_reads']==[89,252] and not baseline['extra_extents']
    choices, build = candidates(data)
    feasible = [row for k in choices if (row:=allocation(d,caps,k))]
    def best(valid):
        options = [row for row in feasible if bool(row['extra_extents']) != valid and
                   all(a <= b for a,b in zip(row['predicted_fat_reads'],[89,252]))]
        if not options:
            return None
        selected = min(options,key=lambda r:(sum(r['predicted_fat_reads']),len(r['extra_extents']),
                                              len(choices[r['clusters']])))
        subset = choices[selected['clusters']]
        size, pin = build(set(subset))
        assert (size+511)//512==selected['clusters']
        return dict(selected, records=len(subset), bytes=size, sha256=pin, matched_images=257)
    # Lower bound for this single variable, even allowing sizes that may not encode.
    bound = min((row for k in range(min(choices),d['up'][BT]+1)
                 if (row:=allocation(d,caps,k)) and not row['extra_extents']
                 and all(a<=b for a,b in zip(row['predicted_fat_reads'],[89,252]))),
                key=lambda r:sum(r['predicted_fat_reads']))
    return dict(version=R14, physical=False, installed=False, release=False,
                predicted_only=True, control=baseline, distinct_sizes=len(choices),
                screened_range=[min(choices),d['up'][BT]], ideal_bound=bound,
                in_envelope=best(True), rejected_extent_growth=best(False))


if __name__ == '__main__':
    print(json.dumps(check(),indent=2))
