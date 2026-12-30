"""Restore the .061 opaque DMB notice boundary on reviewed enhanced art only."""
from hashlib import sha256
from struct import unpack_from,pack_into

from oasis58_av import AV_CAMERA_RESOURCES,AV_PROTECTED_SHOTS,index_layout,bitmap_layout
from oasis91_rear import SOURCE89,MEDIA95

NOTICE=497
KEYS=(0,0xf81f,0xf818)
PINS={SOURCE89:'41a2f5a2e5acb95b4c8ceabceea07179c4e5737f8179a56fc4c6288ca3d0e88f',
      MEDIA95:'10e26e34c6aa86e7fc7040f3d7ec6a39b267e7c9a1a8865b300873bbcedbbfab'}


def layout(data):
    index,count,base,shots=index_layout(data)
    pos=index+20*NOTICE
    if count!=675 or NOTICE in AV_CAMERA_RESOURCES or any(
            data[pos:pos+16] in shots[i] for i in AV_PROTECTED_SHOTS):
        raise ValueError('unexpected .061 DMB control')
    start=base+unpack_from('<I',data,pos+16)[0]
    first,last,width,height,stride=bitmap_layout(data,start)
    if (width,height,stride)!=(673,72,674) or last-first!=height*stride*2:
        raise ValueError('different notice dimensions')
    return first,last


def opaque(data):
    digest=sha256(data).hexdigest()
    if digest not in (SOURCE89,MEDIA95):
        raise ValueError('reviewed enhanced art only')
    first,last=layout(data)
    # Extend the adjacent background by at most five pixels. .061 has no
    # transparent texels here. Do not change the row padding or any sprite.
    out=bytearray(data)
    for y in range(72):
        row=first+1348*y
        width=(5,3,2,1,1)[min(y,71-y)] if min(y,71-y)<5 else 0
        for edge,direction in ((row,2),(row+1344,-2)):
            color=unpack_from('<H',data,edge+width*direction)[0]
            if color in KEYS:
                raise ValueError('transparent edge sample')
            for x in range(width):
                at=edge+x*direction
                if unpack_from('<H',data,at)[0]!=0xf818:
                    raise ValueError('different enhanced mask')
                pack_into('<H',out,at,color)
    if sha256(out).hexdigest()!=PINS[digest]:
        raise ValueError('notice output mismatch')
    return bytes(out)
