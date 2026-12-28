"""PC48 NAVI/Touch comparison. Both positives must pass every base test."""
import json
from check89_return import read_trial,ROOT,DOC
from check89_occluded import rejection
from check89_renderer import RETURN_BUTTON


def pair(path):
    folder=DOC/'oasis89'
    tag='mtls89render'+path+'Session'
    failed=rejection(tag+'1')
    passed=read_trial(tag+'2')
    for rec,suffix in ((failed,'-rejected.json'),(passed,'-return.json')):
        assert rec==json.loads((folder/(rec['tag']+suffix)).read_bytes())
    assert [s['n'] for s in failed['bad']]==[1]
    c=json.loads((ROOT/(tag+'2')/'closed89.json').read_bytes())
    old=json.loads((ROOT/(tag+'1')/'closed89.json').read_bytes())
    assert old['idle_requests']>0 and 'idle_requests' not in c
    assert c['renderer']==old['renderer'] and c['navi']['counts'][-1]==[1,2,1]
    stamps={e['name']:e['tick'] for e in passed['route']['events']}
    request=stamps['home-aa' if path=='Touch' else 'second']
    resume=c['surfaces'][30]['tick']
    assert request<stamps['granted']<resume<stamps['back']
    for label in ['map','back']+(['home-aa'] if path=='Touch' else []):
        display={'map':'keys','back':'back','home-aa':'button'}[label]
        if label!='home-aa' and path!='Keys':continue
        assert (ROOT/(tag+'2')/('nav-'+label+'.png')).read_bytes()==(
            folder/('session89-'+display+'.png')).read_bytes()
    return dict(tag=tag+'2',rejected=tag+'1',first_bad=1,total=c['video'],
                focus=c['navi']['counts'][-1],map=stamps['map']-stamps['before'],
                grant=stamps['granted']-request,first_resumed=resume-request,
                resumed_idr=c['ack'][30]['keyframe'],last=stamps['back']-request)


if __name__=='__main__':
    if not __debug__:raise ValueError('assertions required')
    result=dict(physical=False,frequency=32768,button=RETURN_BUTTON,
                paths=[pair(s) for s in ('Keys','Touch')])
    raw=(json.dumps(result,indent=2)+'\n').encode()
    dst=DOC/'oasis89/sessions89.json'
    if dst.exists():assert dst.read_bytes()==raw
    else:
        with dst.open('xb') as f:f.write(raw)
    for rec in result['paths']:
        print(rec['tag'],rec['first_resumed'],round(rec['first_resumed']/32.768,2))
