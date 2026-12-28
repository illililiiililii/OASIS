"""Lossless, record-local AV replacement for PC-only .061 tests.

No file I/O. Never change the source. Publish only the completely decoded and
verified picture. The external caller must verify the full bundle and original
file against trusted image hashes before any individual decode.
"""
from struct import Struct
from hashlib import sha256
import zlib

HEADER=Struct('<4sIII')
IMAGE=Struct('<6I')
BLOCK=Struct('<IHH')
MAX=32768
PROTECTED=frozenset((177,178,179,653,665,666,674))
ABS=0
DELTA=1
KEEP=2


def checksum(data):
    return zlib.crc32(data)&0xffffffff


def build(stock,target,spans,xor):
    if len(stock)!=78216449 or len(target)!=len(stock):raise ValueError('RB extent')
    records=bytearray()
    table=bytearray()
    payload=bytearray()
    offsets={}
    last=0
    prev=-1
    for ident,_,a,b in spans:
        if (ident<=prev or ident>=675 or ident in PROTECTED or a<last or
            not 0<b-a<=768000 or (b-a)%4 or b>len(stock) or stock[last:a]!=target[last:a]):
            raise ValueError('unexpected overlay range')
        records.extend(IMAGE.pack(ident,a,b-a,checksum(stock[a:b]),checksum(target[a:b]),len(table)//BLOCK.size))
        for i in range(a,b,MAX):
            end=min(i+MAX,b)
            new=target[i:end]
            old=stock[i:end]
            if old==new:
                table.extend(BLOCK.pack(0,0,KEEP))
                continue
            direct=zlib.compress(new,9)
            patch=zlib.compress(xor(new,old),9)
            op,compressed=(DELTA,patch) if len(patch)<len(direct) else (ABS,direct)
            if len(compressed)>MAX:raise ValueError('compressed block exceeds the workspace')
            if compressed not in offsets:
                offsets[compressed]=len(payload)
                payload.extend(compressed)
            table.extend(BLOCK.pack(offsets[compressed],len(compressed),op))
        prev,last=ident,b
    if target[last:]!=stock[last:]:raise ValueError('uncovered pixels')
    head=HEADER.pack(b'AV89',len(records)//IMAGE.size,len(table)//BLOCK.size,len(payload))
    return bytes(head+records+table+payload)


class Atlas:
    def __init__(self,data,pin):
        if type(data)!=bytes or sha256(data).hexdigest()!=pin or len(data)<HEADER.size:
            raise ValueError('unverified pack')
        magic,n,count,size=HEADER.unpack_from(data)
        self.index=HEADER.size+IMAGE.size*n
        self.start=self.index+count*BLOCK.size
        if (magic!=b'AV89' or not 0<n<=675 or not n<=count<=n*24 or
            self.start+size!=len(data)):raise ValueError('bad pack size')
        self.data=data
        self.pictures={}
        last=used=0
        prev=-1
        for j in range(n):
            ident,a,length,before,after,first=IMAGE.unpack_from(data,HEADER.size+j*IMAGE.size)
            if (ident<=prev or ident>=675 or ident in PROTECTED or a<last or first!=used or
                not 0<length<=768000 or length%4 or a+length>78216449):
                raise ValueError('bad image descriptor')
            self.pictures[ident]=(a,length,before,after,first)
            used+=(length+MAX-1)//MAX
            last,prev=a+length,ident
        if used!=count:raise ValueError('orphaned block')
        for p,l,k in BLOCK.iter_unpack(data[self.index:self.start]):
            if k==KEEP and not p and not l:continue
            if k not in (ABS,DELTA) or l==0 or l>MAX or p+l>size:raise ValueError('block range')

    def select(self,ident,offset,original,xor):
        if ident not in self.pictures:return original
        a,length,before,after,first=self.pictures[ident]
        if a!=offset or len(original)!=length or checksum(original)!=before:
            raise ValueError('source mismatch')
        result=bytearray(original)
        for j,i in enumerate(range(0,length,MAX)):
            p,l,k=BLOCK.unpack_from(self.data,self.index+BLOCK.size*(first+j))
            if k==KEEP:continue
            end=min(length,i+MAX)
            packed=self.data[self.start+p:self.start+p+l]
            z=zlib.decompressobj()
            piece=z.decompress(packed,end-i+1)
            if len(piece)!=end-i or not z.eof or z.unused_data or z.unconsumed_tail:
                raise ValueError('unexpected unpacked size')
            if k==DELTA:piece=xor(piece,original[i:end])
            result[i:end]=piece
        if len(result)!=length or checksum(result)!=after:
            raise ValueError('do not publish partially modified artwork')
        return bytes(result)
