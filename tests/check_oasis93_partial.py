"""Attribute a rejected R15 edge without changing the existing safety verdict."""
from array import array
from hashlib import sha256
import json

from check85_composite import RGB565,LcdDisplay,countdown_luma,stock85
from check89_camera import explain,reconcile,acquisition,STOCK_PRIMARY
from check96_matched import ROOT,steps,BLACK,digest
from check_oasis93_stage import RUN,UP,receipt
from check_oasis93_side import RADIO_PIN

KEY='MatchedA011R15Enhanced26'
TRACE='e540f4cd93f23a2ff8b72201661bab959b2a7169590dee332d9f544d17c50711'


def verify():
    if not __debug__:raise ValueError('checks required')
    folder=ROOT/('rear96'+KEY)/('compare89sync'+KEY)
    assert folder.resolve(strict=True)==folder
    def read(name):
        return json.loads((folder/(name+'.json')).read_bytes())
    cold=json.loads((RUN/'install-cold.json').read_bytes())
    meta=read('input89')
    assert cold['pins']==receipt()['pins'] and digest(UP/'installed.json')==cold['pins'][1]
    assert meta['dispatcher']==RADIO_PIN and meta['profile']=='a011r15-enhanced' and meta['files']==126
    assert meta['pins']==[cold[k]['pin'] for k in ('seed','install-prepared','install-applied','install-cold')]
    assert meta['layout_proof'] is None and meta['physical'] is False
    result=read('completion89')
    assert result['navi_ready_at_R'] and [(n,g) for n,g,t in result['operator89']]==steps(KEY)
    assert all(0<=t-g<100000 for n,g,t in result['operator89'])
    screens=result['screenshots']
    assert set(screens)=={'consent','map','camera','back','after'}
    assert all(digest(folder/(k+'.png'))==v for k,v in screens.items())
    try:explain(folder)
    except ValueError as e:assert str(e)=='ambiguous boundary'
    else:raise AssertionError('this is the archived rejection only')
    data=(folder/'rear86.jsonl').read_bytes()
    assert sha256(data).hexdigest()==TRACE
    rows=list(map(json.loads,data.splitlines()))
    fields=[r for r in rows if r['event']=='camera75']
    clear,=[r for r in rows if r['event']=='clear']
    req=rows[0]['ticks']
    assert req==result['operator89'][2][2] and clear['ticks']==result['operator89'][3][2]
    assert len(fields)==128 and rows[-1]['returned']
    ddi=list(map(json.loads,(folder/'ddi76.jsonl').read_bytes().splitlines()))
    bus=reconcile(ddi,req,clear['ticks'])
    verdict={}
    for pairs in (8,64):
        try:acquisition([rows[0],*fields[:2*pairs],clear])
        except ValueError as e:verdict[str(pairs)]='FAIL '+str(e)
        else:raise AssertionError('unexpected acquisition')
    raw=stock85()
    px=array('H',raw)
    keys=[i for i,x in enumerate(px) if x==0xf818]
    assert len(keys)==360777 and sha256(raw).hexdigest()==STOCK_PRIMARY
    rgb=b''.join(RGB565[x] for x in px)
    partial=[]
    black=0
    first=complete=None
    for i,e in enumerate(fields):
        n=e['keys']
        tick=e['tick75']-req
        assert (e['seq'],e['edge'],e['video_number'])==(i//2+1,('dma','w1c')[i%2],i//2)
        assert ddi[i+8]['tick']==e['tick75'] and e['expected']==i//2
        if i%2==0:
            luma=countdown_luma(e['expected'],720,576)
            buf=bytearray(len(luma)*2)
            buf[::2]=b'\x80'*len(luma)
            buf[1::2]=luma
            direct=LcdDisplay().convert_uyvy(buf[:685400],700,476,1440,(800,480))
        assert sha256(direct).hexdigest()==e['video']
        assert 0<=n<=len(keys)
        a=keys[n-1]+1 if n else 0
        b=keys[n] if n<len(keys) else len(px)
        ends=[j for j in range(a,b+1) if sha256(raw[:2*j]+bytes(768000-2*j)).hexdigest()==e['primary565']]
        assert ends and not any(px[ends[0]:ends[-1]])
        end=ends[0]
        visible=bytearray(rgb[:end*3]+bytes(len(rgb)-end*3))
        for k in keys[:n]:
            visible[3*k:3*k+3]=direct[3*k:3*k+3]
        assert sha256(visible).hexdigest()==e['rgb']
        if n==0:
            assert e['rgb']==BLACK and e['number'] is None
            black+=int(i%2==0)
        elif n==len(keys):
            assert e['primary565']==STOCK_PRIMARY and e['number']==e['expected']
            if complete is None:complete=tick
        else:
            if first is None:first=tick
            partial.append(dict(seq=e['seq'],edge=e['edge'],tick=tick,possible_end_pixels=ends))
    assert [v['possible_end_pixels'] for v in partial]==[[30400],[30944,30945]]
    assert first<complete and all(r['primary565']==STOCK_PRIMARY for r in fields[6:])
    return dict(key=KEY,physical=False,release=False,strict_error='ambiguous boundary',
                acquisition=verdict,trace=TRACE,partial=partial,black_dma=black,
                first_visible_ticks=first,full_ticks=complete,dma_ticks=bus['dma'],
                full_foreground=23223,verified_rgb_edges=len(fields),tick_hz=32768,
                returned=True,screens=screens,context=digest(folder/'input89.json'))


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
