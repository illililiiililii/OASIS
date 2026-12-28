"""Repack verified .061 AV edits using its existing GC type 8 path. RAM only."""
from hashlib import sha256
from struct import unpack_from,pack_into,pack
import zlib

from oasis89_hot import SOURCE89
from oasis58_av import STOCK,AV_PROTECTED_SHOTS,AV_CAMERA_RESOURCES,bitmap_layout,index_layout
from oasis27_delta import resources
from oasis89_atlas import PROTECTED

LIMIT=1000000


def unpack(payload):
    if payload[:3]!=b'RC\x08' or unpack_from('<I',payload,3)[0]!=len(payload)-7:
        raise ValueError('not a complete type 8 image')
    z=zlib.decompressobj()
    raw=z.decompress(payload[11:],LIMIT+1)
    if len(raw)>LIMIT or not z.eof or z.unconsumed_tail or z.unused_data or raw[:2]!=b'BM':
        raise ValueError('invalid compressed bitmap')
    return b'RC\x01'+pack('<I',4+len(raw))+payload[7:11]+raw


def native(stock,theme):
    if sha256(stock).hexdigest()!=STOCK or sha256(theme).hexdigest()!=SOURCE89:
        raise ValueError('wrong AV source')
    ix,total,head,shots=index_layout(stock)
    if total!=675 or stock[:head]!=theme[:head]:
        raise ValueError('table changed')
    _,records=resources(theme)
    out=bytearray(theme[:head])
    changes={}
    for i in [*range(179),674,*range(179,674)]:
        start,raw=records[i]
        key=ix+20*i
        guid=stock[key:key+16]
        pack_into('<I',out,key+16,len(out)-head)
        if stock[start:start+len(raw)]==raw:
            out.extend(raw)
            continue
        if (i in AV_CAMERA_RESOURCES or i in PROTECTED or
                any(guid in shots[j] for j in AV_PROTECTED_SHOTS)):
            raise ValueError('protected image')
        lo,hi,*_=bitmap_layout(theme,start)
        if (stock[start:lo]!=theme[start:lo] or stock[hi:start+len(raw)]!=theme[hi:start+len(raw)]
                or not 11<len(raw)<=LIMIT+11):
            raise ValueError('non-pixel change')
        compressed=zlib.compress(raw[11:],6)
        item=b'RC\x08'+pack('<I',len(compressed)+4)+raw[7:11]+compressed
        if len(item)>=len(raw) or unpack(item)!=raw:
            raise ValueError('image round trip')
        changes[i]=(len(out),len(item))
        out.extend(item)
    if len(changes)!=646 or index_layout(out)!=(ix,total,head,shots):
        raise ValueError('unexpected revision')
    cursor=head
    for i in [*range(179),674,*range(179,674)]:
        start=head+unpack_from('<I',out,ix+20*i+16)[0]
        size=unpack_from('<I',out,start+3)[0]+7
        item=bytes(out[start:start+size])
        if start!=cursor or (unpack(item) if i in changes else item)!=records[i][1]:
            raise ValueError('altered content')
        cursor+=size
    if cursor!=len(out):raise ValueError('trailing data')
    return bytes(out),changes
