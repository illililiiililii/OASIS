"""RAM-only AV99 packer. No filesystem, external dictionary or nested references."""
from collections import Counter, defaultdict
from hashlib import sha256
import zlib
from oasis89_atlas import ABS, DELTA, KEEP, BLOCK, HEADER, MAX, Atlas

REF = 3  # REF + (base row * 2) + original opcode


def choose(raw, costs, groups, xor):
    """Group matching 128-byte runs, then compare bounded, single-hop alternatives."""
    shared = defaultdict(list)
    for p, data in raw.items():
        for j in range(0, len(data), 128):
            chunk = data[j:j+128]
            if chunk.count(chunk[:1]) < len(chunk)-2:
                shared[len(data), j, chunk].append(p)
    scores = defaultdict(Counter)
    for members in shared.values():
        if 1 < len(members) <= 30:
            for p in members:
                scores[p].update(members)
    edges = defaultdict(dict)
    seen = set()
    for group in groups.values():
        for k, p in enumerate(group):
            if costs[p] < 80:
                continue
            near = set(group[max(0,k-8):k+9])
            near.update(t for t,_ in scores[p].most_common(14))
            for t in sorted(near):
                pair = min(t,p), max(t,p)
                if p == t or pair in seen:
                    continue
                seen.add(pair)
                length = len(zlib.compress(xor(raw[t], raw[p]), 4))
                if length >= max(costs[p], costs[t]):
                    continue
                patch = zlib.compress(xor(raw[t], raw[p]), 9)
                for a,b in (pair, pair[::-1]):
                    if len(patch) < costs[a]:
                        edges[a][b] = patch
    # An anchor may be shared by several rows but must always be independent.
    gain = Counter()
    for p, row in edges.items():
        for t, patch in row.items():
            gain[t] += costs[p]-len(patch)
    protected = set()
    links = {}
    for t in sorted(gain, key=lambda a: (-gain[a], a)):
        if t in links:
            continue
        for p, row in edges.items():
            if p in protected or t not in row:
                continue
            if p not in links or len(row[t]) < len(row[links[p]]):
                links[p] = t
                protected.add(t)
    # Reconsider costly anchor choices. Remove a root only if all dependants
    # can be reassigned to a non-dependent row without increasing total size.
    independent = set(raw).difference(links)
    for t in sorted(tuple(independent)):
        peers = [p for p,a in links.items() if a == t]
        if not edges[t]:
            continue
        choices = {}
        net = 0
        for p in [t]+peers:
            to = min((a for a in edges[p] if a != t and a in independent),
                     key=lambda a: len(edges[p][a]), default=None)
            net += costs[p] if p == t else len(edges[p][t])
            net -= costs[p] if to is None else len(edges[p][to])
            choices[p] = to
        if net > 0 and choices[t] is not None:
            independent.remove(t)
            for p,a in choices.items():
                if a is None:
                    independent.add(p)
                    del links[p]
                else:
                    links[p] = a
    assert not set(links).intersection(links.values())
    return {p: (t, edges[p][t]) for p,t in links.items()}


def build(original, xor):
    if not __debug__ or not isinstance(original, Atlas):
        raise ValueError('require verified AV89')
    data = original.data
    rows = list(BLOCK.iter_unpack(data[original.index:original.start]))
    raw, costs, first = {}, {}, {}
    groups = defaultdict(list)
    for a,n,_,_,start in original.pictures.values():
        for j in range((n+MAX-1)//MAX):
            p, length, op = rows[start+j]
            if op == KEEP or p in raw:
                continue
            blob = data[original.start+p:original.start+p+length]
            raw[p] = zlib.decompress(blob)
            assert len(raw[p]) == min(n-j*MAX,MAX)
            groups[len(raw[p]),j].append(p)
            costs[p], first[p] = length, start+j
    links = choose(raw, costs, groups, xor)
    index, body = bytearray(), bytearray()
    offsets = {}
    for p, length, op in rows:
        if op == KEEP:
            index.extend(BLOCK.pack(0,0,KEEP))
            continue
        if p in links:
            anchor, blob = links[p]
            op += REF+2*first[anchor]
        else:
            blob = data[original.start+p:original.start+p+length]
        if blob not in offsets:
            offsets[blob] = len(body)
            body.extend(blob)
        index.extend(BLOCK.pack(offsets[blob],len(blob),op))
    header = HEADER.pack(b'AV99',len(original.pictures),len(rows),len(body))
    return header+data[HEADER.size:original.index]+index+body

def verify(data, expected, original):
    """Use the approved AV89 descriptor set, including all protected omissions."""
    if (not __debug__ or type(data) != bytes or sha256(data).hexdigest() != expected or
            not isinstance(original, Atlas) or len(data) < original.start):
        raise ValueError('unverified image')
    m,n,k,size = HEADER.unpack_from(data)
    if (m != b'AV99' or n != len(original.pictures) or
            original.index+BLOCK.size*k != original.start or original.start+size != len(data) or
            data[HEADER.size:original.index] != original.data[HEADER.size:original.index]):
        raise ValueError('directory mismatch')
    rows = list(BLOCK.iter_unpack(data[original.index:original.start]))
    old = list(BLOCK.iter_unpack(original.data[original.index:original.start]))
    lengths = [min(MAX,n-i) for _,n,*_ in original.pictures.values() for i in range(0,n,MAX)]
    for j,(p,l,op) in enumerate(rows):
        if op == KEEP:
            if (p,l,op) != old[j]:
                raise ValueError('changed copy')
            continue
        if not 0 < l <= MAX or p+l > size:
            raise ValueError('stream range')
        if op >= REF:
            row,op = divmod(op-REF,2)
            if row >= k or rows[row][2] not in (ABS, DELTA) or lengths[j] != lengths[row]:
                raise ValueError('bad anchor')
        if op != old[j][2]:
            raise ValueError('changed block type')
    return rows
