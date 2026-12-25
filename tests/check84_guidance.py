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
    a,b,c=[shot(i).crop((330,282,768,328)).tobytes() for i in (stop,resume,resume+1)]
    restored=sum(a[x:x+3]==c[x:x+3]!=b[x:x+3] for x in range(0,len(a),3))
    assert restored>2000
    print('stopped, resumed, restored pixels',stop,resume,restored)


if __name__=='__main__':
    check(*map(Path,sys.argv[1:]))
