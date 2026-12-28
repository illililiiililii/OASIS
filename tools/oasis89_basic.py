"""Restore the .061 consent graphic and native control together in private PC memory."""
from hashlib import sha256
import pefile

MANAGER='/application/ucomh_new.exe'
BACKGROUND='/application/bgnavi.bmp'
STOCK='be9fbee622233b65a6f6c5775cee98fa93017ccf115ab53beb181a2ca6b3c029'
A009='1a12e52d085ffe0b050eeccdac6b8b66e96ae5e126c08da776eefa0397928c45'


def button(raw,pe,number):
    item,=[l.data.struct for t in pe.DIRECTORY_ENTRY_RESOURCE.entries if t.id==2
           for n in t.directory.entries if n.id==number
           for l in n.directory.entries if l.id==1042]
    start=pe.get_offset_from_rva(item.OffsetToData)
    if item.Size!=40+388*{101:53,102:51}[number] or start+item.Size>len(raw):
        raise ValueError('button extent')
    return start,raw[start:start+item.Size]


def stock_consent(stock,current):
    if sha256(stock).hexdigest()!=STOCK or sha256(current).hexdigest()!=A009:
        raise ValueError('unrecognized consent input')
    original,prior=pefile.PE(data=stock),pefile.PE(data=current)
    out=bytearray(current)
    y=prior.get_offset_from_rva(0x1528)
    if current[y:y+4]!=bytes.fromhex('703083e3') or original.get_data(0x1528,4)!=bytes.fromhex('953083e3'):
        raise ValueError('different native y coordinate')
    out[y]=0x95
    for number in (101,102):
        offset,shape=button(current,prior,number)
        _,pixels=button(stock,original,number)
        if pixels[:40]!=shape[:40] or pixels==shape:
            raise ValueError('expected changed DIB only')
        out[offset:offset+len(shape)]=pixels
    return bytes(out)
