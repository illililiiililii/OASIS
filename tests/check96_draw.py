"""Compare the actual fourth exposure to the stock .061 foreground copy, at 20M."""
from hashlib import sha256
import json
from pathlib import Path

from check89_path import timeline
from check89_camera import ROOT,DOC,explain,complete
from check95_early import TARGETS,STATUS_PIN,PINS,PREF


def trace(folder):
    tag='compare89syncDesktop95Media20'
    assert folder.name==tag
    meta=json.loads((folder/'input89.json').read_bytes())
    assert (meta['mode'],meta['profile'],meta['at'],meta['preference'])==('media95','enhanced',20000000,PREF)
    assert meta['files']==125 and meta['operator89']=='device-poll'
    layout=meta['layout_proof']
    assert layout['renderer']['trial']==STATUS_PIN and layout['renderer']['physical'] is False
    assert layout['source']==PINS['original'] and layout['result']==PINS['media95']
    proof=explain(folder)
    assert complete(proof['full']) and proof['returned']
    assert [(e,t)for e,t,_ in proof['completion']['operator89']]==TARGETS
    assert not proof['post_dma']['requests']
    proof['draw']=list(map(list,proof['draw']))
    raw=(folder/'draw89.json').read_bytes()
    phases=timeline(tag,meta,proof,raw)
    assert phases['api']=='BitBlt' and phases['source']==sha256(raw).hexdigest()
    raw_frames=(folder/'rear86.jsonl').read_bytes()
    frames=[e for e in map(json.loads,raw_frames.splitlines())if e['event']=='camera75']
    ticks=[x['ticks']-proof['request']for x in frames[:10]]
    assert ticks[0]==phases['dma'] and all(k['seq']==i//2+1 and k['edge']==('dma','w1c')[i%2]
                                        for i,k in enumerate(frames))
    start,end=[phases['calls'][k]for k in ('0x790e0','0x79104')]
    assert ticks[5]<start<ticks[6]<ticks[7]<end<ticks[8]
    assert all(x['keys']==0 for x in frames[:6]) and proof['first_image']['tick']==ticks[6]
    return dict(sha256=proof['hash'],program=phases['program'],draw=phases['source'],
                dma=ticks[0],dispatch=phases['dispatch'],setup=phases['setup'],window=phases['window'],
                paint=phases['paint'],layer=phases['layer'],screen=phases['screen'],
                start=start,end=end,fourth=ticks[6],fourth_minus_start=ticks[6]-start,
                keys=[x['keys']for x in frames[:10]],visible=proof['changes'][:4],
                first8=proof['first8'],full=proof['full'])


def compare():
    if not __debug__:
        raise ValueError('checks required')
    tag='compare89syncDesktop95Media20'
    base=trace(ROOT/tag)
    next_run=trace(Path(__file__).resolve().parents[2]/'Workspace/astra92/rear96Desktop95Media20'/tag)
    assert base['program']==next_run['program'] and base['first8']=='pass'
    assert base['full']['seq']==4 and next_run['full']['seq']==5 and next_run['first8']!='pass'
    saved=json.loads((DOC/'oasis91/rear96Desktop95Media20.json').read_bytes())
    assert saved['full']['ticks']==next_run['full']['tick'] and saved['dma']['ticks']==next_run['dma']
    return dict(unit='CE ticks at 32768 Hz',prior=base,current=next_run)


if __name__=='__main__':
    print(json.dumps(compare(),indent=2,allow_nan=False))
