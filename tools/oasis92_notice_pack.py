"""Repack just the three private DMB blocks of the .061 AV101 direct overlay."""
from hashlib import sha256
import zlib

from oasis89_atlas import HEADER,IMAGE,BLOCK,MAX,ABS,checksum
from oasis99_atlas import REF
from oasis92_notice import PINS,SOURCE89,NOTICE,layout

DIRECT='ac3cdaa745f15097236b80afcd6c1583c696361c72d3882c66684e6402e84d8d'


def repack(data,art):
    if sha256(data).hexdigest()!=DIRECT or sha256(art).hexdigest()!=PINS[SOURCE89]:
        raise ValueError('reviewed AV101 direct and opaque artwork required')
    magic,count,n,size=HEADER.unpack_from(data)
    index=HEADER.size+count*IMAGE.size
    start=index+n*BLOCK.size
    directory=list(IMAGE.iter_unpack(data[HEADER.size:index]))
    rows=list(BLOCK.iter_unpack(data[index:start]))
    loc,=[j for j,item in enumerate(directory) if item[0]==NOTICE]
    ident,a,length,original,_,first=directory[loc]
    end=a+length
    if (a,end)!=layout(art) or length!=97056 or first!=1787:
        raise ValueError('different notice layout')
    low=rows[first][0]
    high=low
    replacement=bytearray()
    for j,p in enumerate(range(a,end,MAX),first):
        at,used,op=rows[j]
        if at!=high or op!=ABS:
            raise ValueError('expected adjacent independent streams')
        high+=used
        raw=art[p:min(p+MAX,end)]
        chunk=zlib.compress(raw,9)
        if zlib.decompress(chunk)!=raw or len(chunk)>MAX:
            raise ValueError('invalid replacement stream')
        rows[j]=(low+len(replacement),len(chunk),ABS)
        replacement.extend(chunk)
    change=len(replacement)-(high-low)
    # Relocate offsets without changing the order or the shared payloads.
    for j,(at,used,op) in enumerate(rows):
        if first<=j<first+3:
            continue
        if (at<high and at+used>low) or (op>=REF and first<=(op-REF)//2<first+3):
            raise ValueError('shared notice byte range or reference')
        if at>=high:
            rows[j]=(at+change,used,op)
    directory[loc]=(ident,a,length,original,checksum(art[a:end]),first)
    return b''.join((HEADER.pack(magic,count,n,size+change),
                     b''.join(IMAGE.pack(*r) for r in directory),
                     b''.join(BLOCK.pack(*r) for r in rows),
                     data[start:start+low],replacement,data[start+high:]))
