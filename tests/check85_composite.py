"""Reconstruct keyed scanout at archived ISP edges. Never upgrades a failed LCD."""
from array import array
from hashlib import sha256

from gd13my_display import LcdDisplay, RGB565
from gd13my_countdown import countdown_luma
from check85_front import stock85
from oasis79_order import read


def late_copy97(raw,event,start,limit):
    """Verify an OEM colour run inside a partial copy, after the gate only.

    The key count can be constant across a red guide line. Require exactly
    one full primary image to match and leave the RGB comparison to match85.
    Neither a zero-filled ambiguity nor any of the first eight pairs qualifies.
    """
    if (len(raw)!=768000 or event['event']!='camera75' or event['seq']<=8 or
            not 0<event['keys']<360777 or not 0<start<limit<384000 or
            start//800!=limit//800):
        raise ValueError('ambiguous boundary')
    run=array('H',raw[2*start:2*limit])
    if len(set(run))!=1 or run[0] in (0,0xf818):
        raise ValueError('unverified colour run')
    candidates=[]
    for i in range(start,limit+1):
        if sha256(raw[:2*i]+bytes(768000-2*i)).hexdigest()==event['primary565']:
            candidates.append(i)
    if len(candidates)!=1:
        raise ValueError('ambiguous primary copy')
    return candidates[0]


def match85(frames,raw,*,camera88=False,all89=False):
    if len(raw)!=768000:
        raise ValueError('foreground length')
    pixels=array('H',raw)
    rgb=b''.join(RGB565[v] for v in pixels)
    pos=[i for i,v in enumerate(pixels) if v==0xf818]
    if len(pos)!=360777:
        raise ValueError('stock foreground key count')
    if camera88:
        key_plane=bytes((24,248))*384000
        occupied=[i for i,v in enumerate(pixels) if v!=0xf818]
    result=[]
    count=8
    if camera88:
        # Diagnostics can explain a late surface but cannot change the
        # independent acquisition() verdict for the original 8 pairs.
        first=next((r['seq'] for r in frames if r['event']=='camera75'
                    and r['keys']==len(pos)),64)
        if type(first)!=int or not 1<=first<=(384 if all89 else 64):
            raise ValueError('invalid foreground sequence')
        count=max(12,first)
        if all89:
            n=sum(r['event']=='camera75' for r in frames)
            if n%2 or not 128<=n<=768:
                raise ValueError('incomplete extended observation')
            count=n//2
            if any(r['event']=='camera75' and not 1<=r['seq']<=count for r in frames):
                raise ValueError('out-of-window edge')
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
        if type(n)!=int or not 0<=n<=(384000 if camera88 else len(pos)):
            raise ValueError('invalid key count')
        fill=0
        if camera88 and n and sha256(key_plane[:2*n]+bytes(768000-2*n)).hexdigest()==e['primary565']:
            # The key fills a prefix before GDI adds the OEM warning.
            end=0
            fill=n
            proof=key_plane[:2*n]+bytes(768000-2*n)
        elif camera88 and n>len(pos):
            # The foreground is replacing keys, not initially black pixels.
            # Its last non-key pixel gives the minimal verifiable prefix.
            end=occupied[384000-n-1]+1
            fill=384000
            proof=raw[:2*end]+key_plane[2*end:]
        else:
            end=pos[n-1]+1 if n else 0
            limit=pos[n] if n<len(pos) else len(pixels)
            if end!=limit:
                if not (camera88 and all89):
                    raise ValueError('ambiguous boundary')
                end=late_copy97(raw,e,end,limit)
            if camera88:
                proof=raw[:2*end]+bytes(768000-2*end)
        if camera88 and sha256(proof).hexdigest()!=e['primary565']:
            raise ValueError('unverified primary copy')
        luma=countdown_luma(e['expected'],720,576)
        buf=bytearray(len(luma)*2)
        buf[::2]=b'\x80'*len(luma)
        buf[1::2]=luma
        direct=LcdDisplay().convert_uyvy(buf[:685400],700,476,1440,(800,480))
        if sha256(direct).hexdigest()!=e['video']:
            raise ValueError('direct camera mismatch')
        if fill:
            visible=bytearray(len(rgb))
            visible[:3*fill]=direct[:3*fill]
            for j in occupied:
                if j>=end:
                    break
                visible[3*j:3*j+3]=rgb[3*j:3*j+3]
        else:
            visible=bytearray(rgb[:end*3]+bytes(len(rgb)-end*3))
            for j in pos[:n]:
                visible[3*j:3*j+3]=direct[3*j:3*j+3]
        if sha256(visible).hexdigest()!=e['rgb']:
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
