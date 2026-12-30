"""Resample nothing. Replay the exact captured ISP edges through both LCD backends."""
from array import array
from bisect import bisect_left
from copy import copy
from hashlib import sha256
from time import thread_time_ns
import json
from check89_camera import ROOT, DOC, stock85, bands
from check89_rgb import LcdDisplay, Native89, plane, video, capture
from gd13my_countdown import countdown_luma

OUT=DOC/'oasis89'


def digest(data):
    return sha256(data).hexdigest()


def primary(pixels, positions, r, *, late=False):
    # This experiment accepts only the OEM SRCCOPY over black case.
    n=r['keys']
    if type(n) is not int or not 0<=n<=len(positions):
        raise ValueError('unsupported key or fill')
    stop=positions[n-1]+1 if n else 0
    limit=positions[n] if n<len(positions) else 384000
    if stop!=limit:
        if not late:
            raise ValueError('unresolved cut')
        from check85_composite import late_copy97
        stop=late_copy97(pixels,r,stop,limit)
    raw=pixels[:stop*2]+bytes(768000-stop*2)
    if digest(raw)!=r['primary565']:
        raise ValueError('primary hash')
    # Ignored second half of each virtual row is deliberately nonzero.
    data=b''.join(raw[i:i+1600]+b'\xad'*1600 for i in range(0,768000,1600))
    return stop,data


def dual():
    g=LcdDisplay()
    g.active=plane(1,800,480,1600)
    g.color_key=0xf818
    g.global_alpha=(255,255)
    g.uyvy=((0,)*7,video(2,0,0,800,480,700,476,40))
    other=copy(g)
    other._native89=Native89()
    return g,other


def audit(tag):
    assert tag.startswith('compare89') and tag.isalnum()
    r=json.loads((OUT/(tag+'.json')).read_bytes())
    data=(ROOT/tag/'rear86.jsonl').read_bytes()
    if digest(data)!=r['hash']:raise ValueError('unmatched journal')
    fs=[x for x in map(json.loads,data.splitlines()) if x['event']=='camera75']
    assert len(fs)==2*r['pairs']
    (enter,_,owner),(finish,_,owner2)=[x for x in r['draw'] if x[1] in ('0x790e0','0x79104')]
    assert owner==owner2 and enter < finish
    pixels=stock85()
    pos=[i for i,v in enumerate(array('H',pixels)) if v==0xf818]
    upper,guide=bands(pixels)
    assert len(pos)==360777
    displays=dual()
    cpu=[0,0]
    partial=[]
    full=before=between=after=0
    prior=0
    trace=sha256()
    for k,e in enumerate(fs):
        assert (e['seq'],e['edge'])==(k//2+1,('dma','w1c')[k%2])
        t=e['tick75']-r['request']
        before+=t<enter
        between+=enter<=t<=finish
        after+=finish<t
        n,front=primary(pixels,pos,e)
        assert n>=prior
        prior=n
        if 0<n<384000:
            partial.append(dict(tick=t,since_enter=t-enter,to_exit=finish-t,seq=e['seq'],edge=e['edge'],
                rows=n//800,col=n%800,warning=bisect_left(upper,n),guide=bisect_left(guide,n)))
        if n==384000:full+=1
        luma=countdown_luma(e['expected'],720,576)
        yuv=bytearray(len(luma)*2)
        yuv[::2]=b'\x80'*len(luma)
        yuv[1::2]=luma
        mem={1:front,2:yuv}
        values=[None,None]
        for j in ((0,1) if k%2==0 else (1,0)):
            start=thread_time_ns()
            values[j]=capture(displays[j],mem)
            cpu[j]+=thread_time_ns()-start
        if values[0]!=values[1] or digest(values[0][1][-1152000:])!=e['rgb']:
            raise ValueError((tag,e['seq'],e['edge'],'different composition'))
        trace.update(bytes.fromhex(e['rgb']))
    assert before+between+after==len(fs) and full>=2
    return dict(tag=tag,journal=r['hash'],rgb_sequence=trace.hexdigest(),edges=len(fs),
                full=full,bracket=[enter,finish],before=before,inside=between,after=after,
                partial=partial,strict_gate=r['first8'],CPU_ns=cpu)


if __name__=='__main__':
    import sys
    if not __debug__: raise ValueError('assertions required')
    for tag in sys.argv[1:]:
        proof=audit(tag)
        dst=OUT/(tag+'-phase.json')
        with dst.open('x',encoding='utf8',newline='\n') as out:
            json.dump(proof,out,indent=2)
            out.write('\n')
        print(tag,proof['edges'],len(proof['partial']),proof['CPU_ns'],flush=True)
