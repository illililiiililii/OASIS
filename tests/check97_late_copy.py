"""Exercise the ambiguous red scanline against recorded primary pixels only."""
from array import array
from hashlib import sha256
import json
from check85_composite import late_copy97,stock85
from check89_phase import primary
from check96_acquisition import ROOT


def check():
    if not __debug__:
        raise ValueError('checks required')
    key='Matched96A010UndoEnhanced26'
    folder=ROOT/('rear96'+key)/('compare89sync'+key)
    data=(folder/'rear86.jsonl').read_bytes()
    fields=[r for r in map(json.loads,data.splitlines()) if r['event']=='camera75' and r['seq']==188]
    assert [r['edge'] for r in fields]==['dma','w1c']
    pixels=stock85()
    pos=[i for i,v in enumerate(array('H',pixels)) if v==0xf818]
    assert len(pos)==360777
    cuts=[]
    for f in fields:
        a,b=pos[f['keys']-1]+1,pos[f['keys']]
        assert (a,b)==(297023,297335)
        assert pixels[2*a:2*b]==b'\x00\xf8'*(b-a)
        try:
            primary(pixels,pos,f)
        except ValueError as e:
            assert str(e)=='unresolved cut'
        else:
            raise AssertionError('prior check should still reject')
        end,_=primary(pixels,pos,f,late=True)
        assert end==297056
        cuts.append(dict(edge=f['edge'],row=end//800,x=end%800,candidates=b-a+1,
                         primary=f['primary565'],lcd=f['rgb']))
    def reject(raw,event,start=a,limit=b):
        try:
            late_copy97(raw,event,start,limit)
        except ValueError:
            return
        raise AssertionError('unverified candidate')
    for seq in range(1,9):
        reject(pixels,dict(f,seq=seq))
    for change in (dict(primary565='0'*64),dict(keys=0),dict(keys=len(pos)),dict(event='clear')):
        reject(pixels,dict(f,**change))
    for value in (b'\0\0',b'\x18\xf8'):
        reject(pixels[:2*a]+value*(b-a)+pixels[2*b:],f)
    reject(pixels[:2*a]+b'\x01\xf8'+pixels[2*a+2:],f)
    reject(pixels,f,a,b+800)
    return dict(physical=False,sha256=sha256(data).hexdigest(),cuts=cuts,rejections=16)


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
