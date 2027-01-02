"""Audit fixed-input .061 boot controls, preserving the original first-eight decision."""
import json
from pathlib import Path
from unittest.mock import patch

import check89_seek as seek
from check89_camera import explain,complete
from check89_live import chain
from check89_sync import MATCH96,contact,MEDIA_CONTROL96,EARLY13
from check94_camera import digest,STEPS,PREF
from check96_acquisition import BLACK,ROOT


def check_pair(meta):
    from check93_cam93 import PINS
    from check96_acquisition import DOC
    key='Matched96A010Enhanced26'
    control=ROOT/('rear96'+key)/('compare89sync'+key)/'input89.json'
    assert control.resolve(strict=True)==control
    proof=json.loads((DOC/('rear96'+key+'.json')).read_bytes())
    assert digest(control)==proof['context'] and proof['key']==key
    old=json.loads(control.read_bytes())
    assert old['layout_proof'] is None and old['mode']=='original'
    change=meta['layout_proof']
    assert set(change)=={'mode','source','result','sectors','untouched'}
    assert change['mode']=='media95' and change['source']==PINS['original']
    assert change['result']==PINS['media95'] and change['untouched']==124 and change['sectors']>0
    assert meta==dict(old,mode='media95',layout_proof=change)


def steps(key):
    if key not in MATCH96:raise ValueError('unrecognized input')
    if key in EARLY13:
        return STEPS[:2]+[('rear',20000000),('clear',21000000),('observe',22000000),('end',23500000)]
    return STEPS


def audit(key):
    if not __debug__ or key not in MATCH96:
        raise ValueError('fixed cold controls only')
    root=ROOT/('rear96'+key)
    folder=root/('compare89sync'+key)
    assert folder.resolve(strict=True)==folder and contact(key)==STEPS[0][1]
    meta=json.loads((folder/'input89.json').read_bytes())
    assert (meta['profile'],meta['mode'],str(meta['at']//1000000),'path')==MATCH96[key]
    expected=steps(key)
    assert meta['at']==expected[2][1] and meta['trace']=='trace' and meta['operator89']=='device-poll'
    assert meta['preference']==PREF and meta['physical'] is False
    from check89_sync import LINEAR97
    if key==LINEAR97:
        from check97_rollback_layout import same_input,expected_layout
        same_input(meta,expected_layout())
    elif key=='MatchedR14RollbackTail26':
        from check_a011_r14_tail_control import validate
        validate(meta)
    elif key==MEDIA_CONTROL96:
        check_pair(meta)
    elif key=='Ram94Persist26':
        from check_oasis94_cow import check_meta
        check_meta(meta,folder)
    else:
        assert meta['layout_proof'] is None
    journals,app=chain(meta['profile'])
    assert meta['pins']==[h for _,h in journals] and meta['files']==len(app)
    assert meta['dispatcher']==app['/application/av/gddmedia.exe'].hex()
    proof=explain(folder)
    result=proof['completion']
    assert [(name,target) for name,target,_ in result['operator89']]==expected
    assert all(0<=t-goal<100000 for _,goal,t in result['operator89'])
    screens=result['screenshots']
    assert set(screens)=={'consent','map','camera','back','after'}
    assert all(digest(folder/(k+'.png'))==v for k,v in screens.items())
    observed=json.loads((folder/'timing96.json').read_bytes())
    req,off,end=observed['edges']
    assert [e['op'] for e in observed['edges']]==['rear','clear','end']
    assert req['tick']==proof['request'] and off['tick']==proof['clear']<end['tick']
    assert req['ready']==result['navi_ready_at_R']
    rows=[r for r in map(json.loads,(folder/'rear86.jsonl').read_bytes().splitlines())
          if r['event']=='camera75']
    assert len(rows)==2*proof['pairs']>=16
    black=0
    for i,(r,e) in enumerate(zip(rows,observed['frames'],strict=True)):
        seq=i//2+1
        assert e['tick']==r['ticks'] and e['seq']==r['seq']==seq
        assert e['edge']==r['edge']==('dma','w1c')[i%2]
        assert r['isp']['frames']==seq and r['isp']['irq']==seq-1+i%2
        assert r['isp']['active'] and not r['isp']['rejected']
        assert r['video_number']==r['expected']==seq-1
        if r['edge']=='dma' and r['rgb']==BLACK:
            assert not r['keys'] and r['number'] is None and r['base']==BLACK
            black+=1

    def at(p):
        if not p:
            return None
        v,=[e for e in observed['frames'] if (e['seq'],e['edge'])==(p['seq'],p['edge'])]
        assert v['tick']==req['tick']+p['tick']
        return dict(**p,guest_s=round(p['tick']/32768,6),during=v['tick']<off['tick'],
                    host_s=round((v['host']-req['host'])/1e9,6),
                    cpu_s=round((v['cpu']-req['cpu'])/1e9,6))

    first,full=at(proof['first_image']),at(proof['full'])
    resource=None
    if full:
        assert complete(full) and first and first['tick']<=full['tick']
        with patch.object(seek,'ROOT',root):
            io=seek.match_trace(folder,proof)
        resource=io['records'][674]
        assert resource['length']==768081 and resource['observed_sectors']==1501
    return dict(key=key,profile=meta['profile'],physical=False,files=len(app),
                inputs=result['operator89'],map_ready=req['ready'],returned=proof['returned'],
                first8=proof['first8'],black_dma=black,pairs=proof['pairs'],first=first,full=full,
                first_number=at(proof['first_number']),trace=proof['hash'],screens=screens,
                record674=resource,dispatcher=meta['dispatcher'],runs=meta['runs'],
                context=digest(folder/'input89.json'))


if __name__=='__main__':
    import sys
    print(json.dumps(audit(*sys.argv[1:]),indent=2,allow_nan=False))
