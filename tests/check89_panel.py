"""Inspect only the PC's existing raw DSS register image. Do not schedule VSYNC."""
import json
from hashlib import sha256
from types import SimpleNamespace
from check89_live import Origin89,ROOT
from oasis88_package import DOC
from gd13my_display import LcdDisplay,DISPC


def decode(words):
    if len(words)!=10 or any(type(n)!=int or not 0<=n<=0xffffffff for n in words):
        raise ValueError('bad panel snapshot')
    control, line, h, v, divisor, size, status, enable, base, row_inc=words
    lcd, pcd=(divisor>>16)&255, divisor&255
    w, height=(size&2047)+1, ((size>>16)&2047)+1
    htotal=w+(h>>20)+((h>>8)&4095)+(h&255)+3
    vtotal=height+(v>>20)+((v>>8)&4095)+(v&255)+1
    # No inference of clock frequency, electrical connection or active scanline.
    valid=bool(control&1 and control&8 and lcd and pcd>=2 and size and not size&0xf800f800)
    return dict(enabled=bool(control&1),tft=bool(control&8),geometry=[w,height],
                dividers=[lcd,pcd],totals=[htotal,vtotal] if valid else None,
                functional_clocks_per_frame=htotal*vtotal*lcd*pcd if valid else None,
                line_register=line,irqstatus=status,irqenable=enable,base=hex(base),gfx_row_increment=row_inc)


def check():
    d=LcdDisplay()
    g=SimpleNamespace(display=d,panel_trace=True,panel89=[],clock_ticks=lambda:1)
    def snap(edge):
        state=bytes(d.data)
        Origin89.sample_panel(g,edge)
        assert state==d.data
        return decode(g.panel89[-1]['registers'])
    assert snap('rear')['totals'] is None
    for off,val in ((0x64,39<<20 | 23<<8 | 7),(0x68,12<<20 | 14<<8 | 3),
                    (0x70,2<<16 | 3),(0x7c,479<<16 |799),(0x40,9)):
        d.write(DISPC+off,4,val)
    r=snap('camera')
    assert r['totals']==[872,510] and r['functional_clocks_per_frame']==872*510*6
    snap('camera')
    assert len(g.panel89)==2
    for div in (0,1,2,1<<16,2<<16|1):
        d.write(DISPC+0x70,4,div)
        assert snap('camera')['totals'] is None
    n=len(g.panel89)
    g.panel_trace=False
    snap('clear')
    assert len(g.panel89)==n


def report(tag):
    if not tag.isalnum() or not tag.startswith('compare89'):
        raise ValueError('invalid journal')
    wd=ROOT/tag
    assert json.loads((wd/'completion89.json').read_bytes())['navi_ready_at_R']
    data=(wd/'panel89.json').read_bytes()
    snapshots=json.loads(data)
    assert [r['tick'] for r in snapshots]==sorted(r['tick'] for r in snapshots)
    assert {'rear','camera','clear','end'} <= {r['edge'] for r in snapshots}
    reverse=[r for r in snapshots if r['edge']=='camera']
    entries=[]
    for r in snapshots:
        x=decode(r['registers'])
        if not entries or (entries[-1]['edge'],entries[-1]['decoded'])!=(r['edge'],x):
            entries.append(dict(**r,decoded=x))
    valid=set(decode(r['registers'])['functional_clocks_per_frame'] for r in reverse)
    proof=dict(tag=tag,sha256=sha256(data).hexdigest(),count=len(reverse),samples=entries,
               scope='Emulated raw register file. No pixel frequency, blanking event, phase or physical LCD completion inferred.')
    blob=(json.dumps(proof,indent=2)+'\n').encode()
    out=DOC/'oasis89'/(tag+'-panel.json')
    if out.exists():
        assert out.read_bytes()==blob
    else:
        with out.open('xb') as f:f.write(blob)
    print(tag,len(reverse),valid,decode(reverse[0]['registers']))


if __name__=='__main__':
    import sys
    if not __debug__: raise ValueError('assertions required')
    check()
    for tag in sys.argv[1:]:
        report(tag)
