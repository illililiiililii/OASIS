"""Verify the .061 route event sequence and matching LCD observations offline."""
import ast
import sys
from hashlib import sha256
from pathlib import Path
from PIL import Image

DISABLED = 'cf25a7506efa0fe9831ac79691367dee347d71cd6d12d77bb11cec00aff8dde3'
STOP = '565cc46fa928d853c641f1f0ab7faab8c677eff17fbad1d6d5287c49aad35235'
RESUME = '68a1e3777e6ddfdff907c825041b1840d30b5fc3ea799b57b7c0c08a47fb5c0a'


def check(folder, log):
    if not __debug__:
        raise ValueError('assertions required')
    lines=log.read_text(encoding='utf-8-sig').splitlines()
    taps=[int(line.split()[-1]) for line in lines if line.startswith("op ['tap'")]
    assert taps==sorted(set(taps)) and lines[-1].startswith('stop guest_stopped')
    arms=[(int(line.split()[1]),line.split()[-1]) for line in lines if line.startswith('stock80 ')]
    rows=[]
    for line in lines:
        if line.startswith('route84 '):
            _,seq,t,pc,lr,args=line.split(maxsplit=5)
            rows.append((int(seq),int(t),pc,ast.literal_eval(args)))
    assert any(i==9 and pc=='0x1918c' and args==[9,1] for i,t,pc,args in rows)
    assert not any(taps[7]<=t<taps[8] and pc=='0x101718' for t,pc in arms)

    def shot(i):
        with Image.open(folder/f'before{i:02}.png') as im:
            assert im.size==(800,480)
            return im.convert('RGB')
    def label(i):
        return sha256(shot(i).crop((24,126,146,168)).tobytes()).hexdigest()
    assert label(8)==DISABLED
    found=[]
    for i in range(10,len(taps)):
        changes=[(pc,args) for n,t,pc,args in rows if n==i and pc in ('0x11c2c8','0x11dbfc')]
        calls=[pc for t,pc in arms if taps[i-1]<=t<taps[i]]
        if '0x101718' not in calls:
            continue
        assert calls[:2]==['0x101718','0x101f4c'] and '0x2f410' in calls
        value=len(found)
        assert changes==[('0x11c2c8',[0,value]),('0x11c2c8',[1,value]),
                         ('0x11dbfc',[value,value])]
        assert label(i)==(STOP,RESUME)[value]
        found.append(i)
    assert len(found)==2
    stop,resume=found
    assert stop+1<resume
    assert any(9<i<stop and pc=='0x1918c' and args==[9,2] for i,t,pc,args in rows)
    # The map road underneath the route is orange too. Require a pixelwise
    # restoration in the same fixed strip to distinguish it from unrelated UI.
    shots=[shot(i) for i in (stop,resume,resume+1)]
    # A panned map and the current-position map have different road geometry.
    # Require the SAME landmark hash throughout, then use its fixed route strip.
    top_by_landmark={
        '0bbc05b1089978b7388802c8e34d8212a6604e27605b694759a11b0eb27a16de':282,
        '9a7c3bad1ffbf6ebbb7243a41317a2b459ef7690fe072de321c06203593998f2':180,
    }
    landmark,={sha256(im.crop((365,24,618,165)).tobytes()).hexdigest() for im in shots}
    top=top_by_landmark[landmark]
    a,b,c=[im.crop((330,top,768,top+46)).tobytes() for im in shots]
    restored=sum(a[x:x+3]==c[x:x+3]!=b[x:x+3] for x in range(0,len(a),3))
    assert restored>2000
    print('stopped, resumed, restored pixels',stop,resume,restored)
    if any(line.startswith('contact84 ') for line in lines):
        # Report every observed tap on this slot, including undelivered actions.
        dispatch=[line.split() for line in lines if line.startswith('dispatch74 ')]
        assert dispatch
        requests=[ast.literal_eval(line[3:].rsplit(' ',1)[0]) for line in lines
                  if line.startswith("op ['tap'")]
        end,=[int(l.split()[-1]) for l in lines if l.startswith("op ['end']")]
        assert end>taps[-1]
        for n in range(13,len(taps)+1):
            until=taps[n] if n<len(taps) else end
            edges=[r for r in dispatch if r[2]=='0xab8d8' and r[-2:]==['89','148']
                   and taps[n-1]<=int(r[1])<until]
            if requests[n-1]!=['tap','89','148']:
                assert not edges and n not in found
                continue
            assert [r[-3] for r in edges]==['0x201','0x202']
            assert edges[0][5]==edges[1][5]
            assert [l.split()[-1] for l in lines if l.startswith(f'contact84 {n} ')]==['down','up']
            # The branch into OASIS is not sufficient evidence of a stock handoff.
            both=[r for r in dispatch if r[-2:]==['89','148'] and taps[n-1]<=int(r[1])<until]
            assert [r[2] for r in both]==['0xab8d8','0xab8dc']*2
            assert all(a[3:]==b[3:] and int(a[1])<int(b[1]) for a,b in zip(both[::2],both[1::2]))
            down,up=[int(r[1]) for r in both[1::2]]
            assert down<up
            acted=[t for t,pc in arms if taps[n-1]<=t<until and pc=='0x101718']
            assert (len(acted)==1 and down<acted[0]<up) if n in found else not acted
            print('stock handoff',n,down,up,'gap',up-down,'action',acted)


if __name__=='__main__':
    check(*map(Path,sys.argv[1:]))
