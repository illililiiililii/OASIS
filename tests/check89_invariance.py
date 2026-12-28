"""Did the new .061 message observer perturb the failing 20M boot? PC files only."""
import json
from hashlib import sha256
from check89_camera import DOC,ROOT

BASE='compare89gc89hold20'
OBS='compare89gc89path20'
FIX=('compare89syncHold','compare89syncPath')


def encode(data):
    raw=json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    return sha256(raw).hexdigest()


def snapshot(tag):
    assert tag in (BASE,OBS,*FIX)
    p=ROOT/tag
    assert p.resolve()==p
    def load(name):
        return json.loads((p/(name+'.json')).read_bytes())
    def digest(name):
        return sha256((p/name).read_bytes()).hexdigest()
    inp=load('input89')
    assert not inp['physical'] and inp['at']==20000000 and inp['mode']=='boot'
    assert inp['profile']=='enhanced' and inp['trace']=='trace'
    if tag in FIX:assert inp['operator89']=='device-poll'
    if tag in (OBS,FIX[1]):
        from check89_path import AV
        assert inp.pop('dispatcher')==AV
    case=json.loads((DOC/'oasis89'/(tag+'.json')).read_bytes())
    completed=load('completion89')
    assert case['completion']==completed and completed['navi_ready_at_R']
    assert case['returned'] and case['hash']==digest('rear86.jsonl')
    mmc=load('mmc89')
    assert len(mmc)==completed['reads']
    common=[]
    for event in load('draw89'):
        if event['kind']=='producer' and event['pc']!='0x78d38':
            common.append(event)
    assert [e['pc'] for e in common]==['0x53780','0x5314c','0x53168','0x5317c',
            '0x53180','0x53194','0x790e0','0x79104']
    return dict(inputs=encode(inp),end=completed['end'],lcd=completed['screenshots'],
                usagedma=case['bus'],request=case['request'],release=case['clear'],
                mmc=encode([m[:4] for m in mmc]),reads=len(mmc),
                rear=case['hash'],ddi=digest('ddi76.jsonl'),files=digest('gc89.json'),
                owners=encode(common),pairs=case['pairs'],first8=case['first8'],
                first_complete=case['full'])


def compare(fixed=False):
    if not __debug__:raise ValueError('assertions required')
    one,two=FIX if fixed else (BASE,OBS)
    a,b=map(snapshot,(one,two))
    if fixed:
        for state,tag in ((a,one),(b,two)):
            data=json.loads((ROOT/tag/'completion89.json').read_bytes())
            seq=data['operator89']
            assert [v[0] for v in seq]==['consent','position','rear','clear','observe','end']
            assert seq[2][2]==state['request'] and seq[3][2]==state['release']
            state['operator89']=seq
    assert a['inputs']==b['inputs']
    delta=[k for k in a if a[k]!=b[k]]
    print('observation differences:',delta)
    if not fixed:assert a['first8'].startswith('FAIL') and a['first_complete']['seq']==5
    p=DOC/'oasis89'/('path20-fixed.json' if fixed else 'path20-baseline.json')
    result=dict(original=one,observed=two,invariant=not delta,
                equal={k:v for k,v in a.items() if k not in delta},
                conflicts={k:[a[k],b[k]] for k in delta})
    out=(json.dumps(result,indent=2)+'\n').encode()
    if p.exists():assert out==p.read_bytes()
    else:
        with p.open('xb') as f:f.write(out)
    if delta:raise RuntimeError('do not attribute timings to the original reproduction')


if __name__=='__main__':
    import sys
    if sys.argv[1:] not in ([],['fixed']):raise ValueError('pinned CE observations only')
    compare(len(sys.argv)>1)
