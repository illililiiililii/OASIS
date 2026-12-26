"""Read captured viewer and DMA evidence. Do not alter the strict acquisition result."""
from pathlib import Path
import json
import sys
from check85_composite import match85, stock85, read, sha256, array, RGB565, countdown_luma, LcdDisplay
from oasis75_camera import acquisition


def viewer(folder, raw):
    events,_,frames=read(folder)
    edges=match85(frames,raw)
    pixels=array('H',raw)
    pos=[i for i,x in enumerate(pixels) if x==0xf818]
    rgb=b''.join(RGB565[x] for x in pixels)
    shots=[]
    for r in events:
        if r['kind']!='viewer85' or not r['frame']:
            continue
        n=r['keys']
        if not isinstance(n,int) or not 0<=n<=len(pos):
            raise ValueError('unexpected key count')
        end=pos[n-1]+1 if n else 0
        if end!=(pos[n] if n<len(pos) else len(pixels)):
            raise ValueError('unproven prefix')
        image=bytearray(rgb[:end*3]+bytes(len(rgb)-end*3))
        if n:
            expected=r['frame']-1
            if r['number'] not in (None,expected):
                raise ValueError('viewer sequence')
            buf=bytearray(b'\x80\x00'*(720*576))
            buf[1::2]=countdown_luma(expected,720,576)
            direct=LcdDisplay().convert_uyvy(buf[:685400],700,476,1440,(800,480))
            for j in pos[:n]:
                image[3*j:3*j+3]=direct[3*j:3*j+3]
        if sha256(image).hexdigest()!=r['rgb']:
            raise ValueError(('viewer sample mismatch',r['tick'],end))
        shots.append(dict(tick=r['tick'],frame=r['frame'],number=r['number'],
                          rows=end//800,column=end%800,keys=n))
    if not shots or not any(s['number'] is not None for s in shots):
        raise ValueError('no camera viewer observation')
    try:
        acquisition([r for r in frames if r.get('seq',0)<=8])
        acquisition(frames)
        verdict='pass'
    except ValueError as exc:
        verdict='FAIL: '+str(exc)
    return dict(acquisition=verdict,viewer=shots,
                phases=[(r['entry'],r['units']) for r in events if r['kind']=='profile81'],
                irq=[(e['seq'],e['edge'],e['keys'],e['lcd']) for e in edges])


if __name__=='__main__':
    if not __debug__ or len(sys.argv)<2:
        raise ValueError('pass viewer trace directories')
    raw=stock85()
    result={p.name:viewer(p,raw) for p in map(Path,sys.argv[1:])}
    print(json.dumps(result,indent=2))
    sys.exit(int(any(row['acquisition']!='pass' for row in result.values())))
