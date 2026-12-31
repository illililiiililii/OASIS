"""Align the closed guide driver and DMA without modifying either capture."""
from hashlib import sha256
from math import sqrt
from pathlib import Path
import json
import struct

DOC=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'
ROOT=DOC.parents[4]/'Workspace/astra62'


def mono(raw):
    data=[]
    for a,b in struct.iter_unpack('<hh',raw):
        if a!=b:
            raise ValueError('not the closed mono pilot')
        data.append(a)
    return data


def levels(x,y):
    xx=sum(t*t for t in x)
    xy=sum(a*b for a,b in zip(x,y,strict=True))
    yy=sum(t*t for t in y)
    if not xx:raise ValueError('empty reference')
    return (sqrt(xx/len(x)),sqrt(yy/len(y)),xy/sqrt(xx*yy) if yy else 0)


def aligned(a,b):
    if not any(a) or not any(b):raise ValueError('no signal')
    start=next(i for i,v in enumerate(a) if v)
    rough=next(i for i,v in enumerate(b) if v)-start
    # The independent marker probe misses only the onset. Fit a later,
    # nonperiodic 2048-frame interval, then verify the next interval.
    pos=start+4096
    if start+rough<128 or pos+4096>len(a) or pos+rough+4224>len(b):
        raise ValueError('alignment window truncated')
    scores=sorted(((levels(a[pos:pos+2048],b[pos+j:pos+j+2048])[2],j)
                   for j in range(rough-128,rough+129)),reverse=True)
    score,shift=scores[0]
    control=levels(a[pos+2048:pos+4096],b[pos+shift+2048:pos+shift+4096])[2]
    if shift+start<0 or min(score,control)<.99 or score-scores[1][0]<.01:
        raise ValueError('invalid or ambiguous alignment')
    windows=[]
    for i in range(10):
        l=start+round(i*44100*8/1000)
        r=start+round((i+1)*44100*8/1000)
        x,y,c=levels(a[l:r],b[l+shift:r+shift])
        windows.append(dict(ms=i*8,driver_rms=round(x,2),dma_rms=round(y,2),
                            ratio=round(y/x,6),correlation=round(c,5)))
    return dict(first=start,frame_offset=shift,correlation=round(score,6),
                runner_up=round(scores[1][0],6),control=round(control,6),windows=windows)


def probe(key):
    rec=json.loads((DOC/('cadence206-'+key+'.json')).read_bytes())
    assert rec['synthetic'] and not rec['physical'] and rec['exact_sink']
    assert rec['markers']['driver']['found']==96 and rec['markers']['dma']['missing']==[0,1,2]
    assert Path(rec['tag']).name==rec['tag'] and rec['tag'].startswith('mtls89renderVoice199')
    folder=ROOT/rec['tag']
    channels=[]
    for f,level in zip(('pilot44100.pcm','bus44100.pcm'),rec['levels'][:2],strict=True):
        raw=(folder/f).read_bytes()
        assert sha256(raw).hexdigest()==level['sha256'] and level['rate']==44100
        assert len(raw)==4*level['frames']
        channels.append(mono(raw))
    return aligned(*channels)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enabled checks required')
    values={k:probe(k) for k in ('reference','first','second')}
    assert values['reference']==values['first']==values['second']
    print(json.dumps(dict(physical=False,synthetic=True,matched=list(values),**values['first']),indent=2))
