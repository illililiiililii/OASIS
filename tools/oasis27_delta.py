"""Local, read-only experiment. No image edits or resource payload exports."""
import json
import zlib
from hashlib import sha256
from struct import Struct, unpack_from
from oasis27_side import ROOT, OLD, OEM, load, app_files
from retheme_gd13my_gcf import index_layout

BASE='ee0260fe6a97651b34dfebc3fbbe7bfaafef50dc8daa2a84e75f53d1f93afeeb'
FINAL='badf25b37b67758dc74a0316ed14fe9e2683f0c9527f039c1b04c9b72248be3e'
ZLIB='53f9c62de6978e85f66d02162ed607bd07c2fb870db35ba6031c99f7df6da297'
ENTRY=Struct('<5I')
LIMIT=32768


def resources(b):
    index,n,start,_=index_layout(b)
    offsets=[start+unpack_from('<I',b,index+20*i+16)[0] for i in range(n)]+[len(b)]
    if offsets[0]!=start or any(a>=c for a,c in zip(offsets,offsets[1:])):
        raise ValueError('Unexpected directory')
    return start,[(i,b[i:j]) for i,j in zip(offsets,offsets[1:])]


def build():
    if not __debug__:
        raise RuntimeError('Assertions required')
    stock=next(b for p,b in app_files(*load(OEM/'GD13MY')) if p.lower()==OLD)
    files={p.lower():b for p,b in app_files(*load(ROOT/'archive')) if p.lower() in (OLD,'/shared/zlibce600.dll')}
    target,dll=files[OLD],files['/shared/zlibce600.dll']
    assert [sha256(b).hexdigest() for b in (stock,target,dll)]==[BASE,FINAL,ZLIB]
    lookup={v:k for k,v in resources(stock)[1]}
    head,items=resources(target)
    directory=[]
    blocks={}
    data=bytearray()
    for pos,raw in [(0,target[:head])]+items:
        for off in range(0,len(raw),LIMIT):
            chunk=raw[off:off+LIMIT]
            if raw in lookup:
                origin=lookup[raw]+off
                size=0
            else:
                if chunk not in blocks:
                    compressed=zlib.compress(chunk,9)
                    blocks[chunk]=(len(data),len(compressed))
                    data.extend(compressed)
                origin,size=blocks[chunk]
            directory.append((pos+off,len(chunk),origin,size,zlib.crc32(chunk)))
    table=b''.join(ENTRY.pack(*row) for row in directory)
    return stock,target,dll,table,bytes(data)


def inspect(parts):
    stock,target,dll,table,data=parts
    cursor=0
    sha=sha256()
    copied=0
    maximum=0
    for pos,n,start,packed,crc in ENTRY.iter_unpack(table):
        assert pos==cursor and 0<n<=LIMIT
        if packed:
            raw=zlib.decompress(data[start:start+packed])
            maximum=max(maximum,packed)
        else:
            raw=stock[start:start+n]
            copied+=n
        assert len(raw)==n and raw==target[pos:pos+n] and crc==zlib.crc32(raw)
        sha.update(raw)
        cursor+=n
    assert sha.hexdigest()==FINAL and cursor==len(target)
    return dict(entries=len(table)//ENTRY.size,bytes=len(table)+len(data),
                table=len(table),stock_reads=copied,output=cursor,max_packed=maximum,
                table_sha=sha256(table).hexdigest(),data_sha=sha256(data).hexdigest(),
                output_sha=sha.hexdigest())


if __name__=='__main__':
    print(json.dumps(inspect(build()),indent=2))
