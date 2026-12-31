"""Non-qualifying evidence only. The exact R6 restored copy boundary remains unknown."""
from array import array
from hashlib import sha256
import json
import sys
from unittest.mock import patch

import check85_composite as comp
import check89_seek as seek
from check89_camera import acquisition,bands,reconcile,stock85,STOCK_PRIMARY
from check96_acquisition import ROOT,DOC,BLACK
from check96_matched import STEPS,digest
from check_a011_wait import inspect
from check_a011_camera import installed

KEY='MatchedA011R6EnhancedUndo26'
TRACE='3eec88e55416b209816888411c7a3257f186bfd0fc84d5243d93bbf1a56e2dba'


def limits(raw,event):
    assert event['event']=='camera75' and event['seq']==19 and event['edge']=='dma'
    assert sha256(raw).hexdigest()==STOCK_PRIMARY and event['keys']==23874
    pos=[i for i,x in enumerate(array('H',raw)) if x==0xf818]
    lo,hi=pos[event['keys']-1]+1,pos[event['keys']]
    assert (lo,hi)==(31455,31460)
    try:
        comp.late_copy97(raw,event,lo,hi)
    except ValueError as e:
        assert str(e)=='unverified colour run'
    else:
        raise AssertionError('original ambiguity check must fail')
    variants={i:raw[:2*i]+bytes(768000-2*i) for i in range(lo,hi+1)}
    bounds=[i for i,b in variants.items() if sha256(b).hexdigest()==event['primary565']]
    assert bounds==[31455,31456] and variants[bounds[0]]==variants[bounds[1]]
    return bounds


def diagnostic():
    folder=ROOT/('rear96'+KEY)/('compare89sync'+KEY)
    assert folder.resolve(strict=True)==folder
    def load(name):return json.loads((folder/(name+'.json')).read_bytes())
    meta=load('input89')
    assert meta['profile']=='a011r6-enhanced-undo' and not meta['physical']
    assert meta['mode']=='original' and meta['at']==26000000 and meta['layout_proof'] is None
    data=(folder/'rear86.jsonl').read_bytes()
    assert sha256(data).hexdigest()==TRACE
    rows=list(map(json.loads,data.splitlines()))
    fields=[r for r in rows if r['event']=='camera75']
    assert len(fields)==128
    clear,=[r for r in rows if r['event']=='clear']
    try:
        acquisition([rows[0],*fields[:16],clear])
    except ValueError as e:
        verdict='FAIL '+str(e)
    else:
        raise AssertionError('first eight failed on this capture')
    assert verdict=='FAIL missing acquisition evidence'
    raw=stock85()
    limits19=limits(raw,fields[36])
    for end in limits19:
        # Local reconstruction only. Both hypotheses must give every
        # recorded primary, direct video and final LCD hash. No release
        # scorer or acquisition test runs inside the diagnostic patch.
        calls=[]
        def cut(pix,event,start,limit):
            assert pix==raw and event is fields[36] and (start,limit)==(31455,31460)
            calls.append(event['seq'])
            return end
        with patch.object(comp,'late_copy97',cut):
            proof=comp.match85(rows,raw,camera88=True,all89=True)
        assert calls==[19] and len(proof)==128
    t=rows[0]['ticks']
    timing=load('timing96')
    req,off,back=timing['edges']
    assert [x['op'] for x in timing['edges']]==['rear','clear','end']
    assert req['tick']==t and req['ready'] and off['tick']==clear['ticks'] and back['tick']==rows[-1]['ticks']
    ddi=list(map(json.loads,(folder/'ddi76.jsonl').read_bytes().splitlines()))
    reconcile(ddi,t,off['tick'])
    for field,stamp,ack in zip(fields,timing['frames'],ddi[8:136],strict=True):
        assert field['seq']==stamp['seq']==ack['frames'] and field['edge']==stamp['edge']
        assert field['ticks']==field['tick75']==stamp['tick']==ack['tick']
        assert field['video_number']==field['expected']==field['seq']-1
    assert all(not r['keys'] and r['rgb']==BLACK for r in fields[:36])
    assert all(0<r['keys']<360777 for r in fields[36:38])
    assert all(r['primary565']==STOCK_PRIMARY and r['keys']==360777 and r['expected']==r['number']
               for r in fields[38:])
    warning,guide=map(len,bands(raw))
    assert (warning,guide)==(8005,15218)
    first=fields[36]['ticks']-t
    full=dict(tick=fields[38]['ticks']-t,seq=20,during=fields[38]['ticks']<off['tick'])
    complete=load('completion89')
    screens=complete['screenshots']
    assert [(n,k) for n,k,_ in complete['operator89']]==STEPS and complete['navi_ready_at_R']
    assert all(0<=v-k<100000 for n,k,v in complete['operator89'])
    assert rows[-1]['returned'] and all(digest(folder/(k+'.png'))==v for k,v in screens.items())
    journals,app=installed(meta['profile'])
    assert meta['pins']==[h for _,h in journals] and meta['files']==len(app)==119
    assert meta['dispatcher']==app['/application/av/gddmedia.exe'].hex()
    with patch.object(seek,'ROOT',folder.parent):
        trace=seek.match_trace(folder,dict(hash=TRACE,profile=meta['profile'],mode='original',
                              request=t,input=meta['at'],full=full))
    record=trace['records'][674]
    wait=inspect(dict(key=KEY,context=digest(folder/'input89.json'),trace=TRACE,runs=meta['runs'],
                      profile=meta['profile'],map_ready=True,returned=True,full=full,
                      inputs=complete['operator89'],record674=record,first8=verdict,black_dma=18))
    comparison={}
    for name in ('rear96Matched96Stock26','a011-r1-undo-camera'):
        source=json.loads((DOC/(name+'.json')).read_bytes())
        ref=source.get('observation',source)
        assert ref['record674']['sha256']==record['sha256'] and ref['dispatcher']==meta['dispatcher']
        assert screens.keys()==ref['screens'].keys() and ref['pairs']==64
        comparison[name]=dict(full_delta=full['tick']-ref['full']['tick'],
            same_screens={k:ref['screens'][k]==v for k,v in screens.items()})
    return dict(diagnostic_only=True,release=False,physical=False,trace=TRACE,first8=verdict,
                standard_check='unverified colour run',ambiguous_pixel_offsets=limits19,
                pairs=64,black_dma=18,partial_pair=19,first_ticks=first,full_ticks=full['tick'],
                warning=warning,guide=guide,returned=True,wait=wait,controls=comparison)


if __name__=='__main__':
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed diagnostic only')
    print(json.dumps(diagnostic(),indent=2))
