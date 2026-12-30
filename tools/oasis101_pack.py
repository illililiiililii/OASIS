"""Keep the existing AV99 reader and .061 image directory. Host preparation only."""
from hashlib import sha256
import zlib

from oasis99_atlas import HEADER, BLOCK, KEEP, MAX, REF, verify


def uncompress(blob):
    reader = zlib.decompressobj()
    try:
        raw = reader.decompress(blob,MAX+1)
    except zlib.error as exc:
        raise ValueError('damaged AV stream') from exc
    if not reader.eof or reader.unused_data or reader.unconsumed_tail or not 0<len(raw)<=MAX:
        raise ValueError('invalid single AV stream')
    return raw


def optimize(base,linked,pin,order,compress):
    """Compare two layouts using exactly the same streams where possible.
    Cold pictures retain all anchor choices. Each consent picture can instead
    use its original independent stream to eliminate a second inflate.
    """
    rows = verify(linked,pin,base)
    old = list(BLOCK.iter_unpack(base.data[base.index:base.start]))
    first_use = {}
    for ident in order:
        if ident in base.pictures:
            _,n,_,_,first = base.pictures[ident]
            for k in range(first,first+(n+MAX-1)//MAX):
                first_use.setdefault(k,None)
    cache = {}

    def smaller(blob):
        if blob not in cache:
            raw = uncompress(blob)
            packed = compress(raw)
            if uncompress(packed)!=raw:
                raise ValueError('recompression mismatch')
            cache[blob] = packed if len(packed)<len(blob) else blob
        return cache[blob]

    def emit(direct):
        body = bytearray()
        offsets = {}
        result = bytearray(linked[:base.start])
        linked_rows = 0
        sequence = {}
        for k in first_use:
            op = rows[k][2]
            if not direct and op>=REF:
                sequence.setdefault((op-REF)//2,None)
            sequence.setdefault(k,None)
        for k in range(len(rows)):
            sequence.setdefault(k,None)
        for k in sequence:
            p,n,op = rows[k]
            if op==KEEP:
                continue
            data = linked
            if direct and k in first_use and op>=REF:
                p,n,op = old[k]
                data = base.data
            linked_rows += int(op>=REF)
            blob = smaller(data[base.start+p:base.start+p+n])
            if blob not in offsets:
                offsets[blob] = len(body)
                body.extend(blob)
            BLOCK.pack_into(result,base.index+BLOCK.size*k,offsets[blob],len(blob),op)
        HEADER.pack_into(result,0,b'AV99',len(base.pictures),len(rows),len(body))
        data = bytes(result+body)
        final = verify(data,sha256(data).hexdigest(),base)
        # Independently prove both stream contents and all original opcodes.
        def payload(i):
            a,b,_=final[i]
            return uncompress(data[base.start+a:base.start+a+b])
        for k,(a,b,op) in enumerate(final):
            if op==KEEP:
                continue
            value=payload(k)
            if op>=REF:
                anchor,op=divmod(op-REF,2)
                value=bytes(x^y for x,y in zip(value,payload(anchor),strict=True))
            p,n,kind=old[k]
            if kind!=op or value!=uncompress(base.data[base.start+p:base.start+p+n]):
                raise ValueError('reconstructed stream mismatch')
        return data,linked_rows
    return emit(False),emit(True)
