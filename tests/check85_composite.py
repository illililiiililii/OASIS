"""Reconstruct keyed scanout at archived ISP edges. Never upgrades a failed LCD."""
from array import array
from hashlib import sha256

from gd13my_display import LcdDisplay, RGB565
from gd13my_countdown import countdown_luma
from check85_front import stock85
from oasis79_order import read


def match85(frames,raw,*,camera88=False):
    if len(raw)!=768000:
        raise ValueError('foreground length')
    pixels=array('H',raw)
    rgb=b''.join(RGB565[v] for v in pixels)
    pos=[i for i,v in enumerate(pixels) if v==0xf818]
    if len(pos)!=360777:
        raise ValueError('stock foreground key count')
    result=[]
    count=12 if camera88 else 8
    fields=[e for e in frames if e['event']=='camera75' and e['seq']<=count]
    if len(fields)!=count*2:
        raise ValueError('incomplete edge sequence')
    for idx,e in enumerate(fields):
        seq=idx//2+1
        plane,=e['planes']
        if ((seq,('dma','w1c')[idx%2])!=(e['seq'],e['edge']) or
                tuple(e['primary'])!=(0x84000000,800,480,3200,1534400) or
                plane!=dict(vid=2,pa=0x84177000,dest=[0,0,800,480],
                            source=[700,476],stride=1440,span=685400) or
                e['dma']!=dict(address='0x84177000',clocks=1440,height=576,pitch=1440,
                               field_lines=288,field_offset='0x249') or
                e['alpha']!=[255,255] or e['key']!=0xf818):
            raise ValueError('unrecognized edge geometry')
        n=e['keys']
        # A completely keyed plane has no warning/guide pixels. Reconstruct
        # it only for attribution, never substitute it for stock foreground.
        key_only=camera88 and n==384000
        if key_only and e['primary565']!=sha256(bytes((24,248))*384000).hexdigest():
            raise ValueError('unverified bare camera')
        if type(n)!=int or (not key_only and not 0<=n<=len(pos)):
            raise ValueError('invalid key count')
        end=pos[n-1]+1 if n and not key_only else 0
        if not key_only and end!=(pos[n] if n<len(pos) else len(pixels)):
            raise ValueError('ambiguous boundary')
        luma=countdown_luma(e['expected'],720,576)
        buf=bytearray(len(luma)*2)
        buf[::2]=b'\x80'*len(luma)
        buf[1::2]=luma
        direct=LcdDisplay().convert_uyvy(buf[:685400],700,476,1440,(800,480))
        if sha256(direct).hexdigest()!=e['video']:
            raise ValueError('direct camera mismatch')
        visible=bytearray(rgb[:end*3]+bytes(len(rgb)-end*3))
        for j in pos[:n]:
            visible[3*j:3*j+3]=direct[3*j:3*j+3]
        if sha256(direct if key_only else visible).hexdigest()!=e['rgb']:
            raise ValueError('composite mismatch')
        result.append(dict(seq=seq,edge=e['edge'],tick=e['tick75'],rows=end//800,
                           column=end%800,keys=n,video=e['video_number'],lcd=e['number'],
                           rgb=e['rgb']))
    return result


if __name__=='__main__':
    import json
    from pathlib import Path
    import sys
    raw=stock85()
    for folder in sys.argv[1:]:
        print(json.dumps(dict(tag=Path(folder).name,fields=match85(read(Path(folder))[2],raw))))
