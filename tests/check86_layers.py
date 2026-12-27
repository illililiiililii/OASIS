"""PC only. Prove the exact extent of the transparent fill and the stock warning layer."""
from array import array
from hashlib import sha256
from pathlib import Path
import json

from check85_composite import stock85, RGB565, countdown_luma, LcdDisplay
from check86_irq import release
from oasis75_camera import STOCK_PRIMARY, STOCK_KEY_PIXELS, acquisition
from oasis76_lifetime import require

LENGTH=800*480
KEY=b'\x18\xf8'


def explain_plane(digest,keys):
    require(type(keys)==int and 0<=keys<=LENGTH,'key count')
    if digest==STOCK_PRIMARY:
        require(keys==STOCK_KEY_PIXELS,'unexpected final key count')
        return 'warning',LENGTH
    # Test the background fill independently. A full key fill suppresses
    # nothing at all, including the area where the warning should be.
    raw=KEY*keys+bytes((LENGTH-keys)*2)
    if sha256(raw).hexdigest()==digest:
        return 'fill',keys
    raise ValueError('no exact foreground reconstruction')


def report(p):
    ddi=list(map(json.loads,(p/'ddi76.jsonl').read_bytes().splitlines()))
    raw=(p/'rear86.jsonl').read_bytes()
    rows=list(map(json.loads,raw.splitlines()))
    q=release(ddi,rows,timing_only=True)
    negative={}
    for name,edges in [('first8',rows[1:17]),('extended',rows[1:-2])]:
        try:
            acquisition([rows[0],*edges,*rows[-2:]])
        except ValueError as err:
            if str(err) not in ('incomplete stock camera foreground','unverified LCD'):
                raise
            negative[name]='FAIL '+str(err)
        else:
            raise ValueError('expected retained negative control')
    return dict(**negative,timing=q,sha256=sha256(raw).hexdigest(),**reconstruction(rows))


def reconstruction(rows):
    source=stock85()
    require(sha256(source).hexdigest()==STOCK_PRIMARY,'changed stock pixels')
    colors=array('H',source)
    opaque=[i for i,x in enumerate(colors) if x!=0xf818]
    require(len(opaque)==LENGTH-STOCK_KEY_PIXELS,'unknown palette')
    changes=[]
    last=direct=None
    first_warning=None
    for i,r in enumerate(rows[1:-2]):
        require(r['alpha']==[255,255] and r['key']==0xf818,'wrong display contract')
        label,n=explain_plane(r['primary565'],r['keys'])
        if i%2==0:
            data=bytearray(b'\x80\0'*(720*576))
            data[1::2]=countdown_luma(r['expected'],720,576)
            direct=LcdDisplay().convert_uyvy(data[:685400],700,476,1440,(800,480))
        require(sha256(direct).hexdigest()==r['video'],'source mismatch')
        if label=='fill':
            result=bytes(direct[:n*3])+bytes((LENGTH-n)*3)
        else:
            result=bytearray(direct)
            for j in opaque:
                result[j*3:j*3+3]=RGB565[colors[j]]
        require(sha256(result).hexdigest()==r['rgb'],'composition mismatch')
        if label=='warning' and first_warning is None:
            first_warning=r['seq']
        if (label,n)!=last:
            changes.append(dict(seq=r['seq'],edge=r['edge'],ticks=r['ticks'],layer=label,
                                keys=r['keys'],prefix_pixels=n,number=r['number']))
        last=label,n
    return dict(edges=len(rows)-3,first_full_warning=first_warning,changes=changes)


if __name__=='__main__':
    import sys
    print(json.dumps({Path(f).name:report(Path(f)) for f in sys.argv[1:]},indent=2))
