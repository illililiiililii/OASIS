"""Investigate the strict 1742 comparison failure without changing its verdict."""
from hashlib import sha256
import json
import sys
from PIL import Image
from check174_route import audit,compare,changes,EXPECTED
from check_a011_motion import ROOT,TAGS,frames,inspect,R8
from check_a011_handoff import reference


def report():
    if not __debug__ or sys.argv[1:]:raise ValueError('fixed 2154 recording only')
    trial='2154'
    installed,old,control=[ROOT/(TAGS[64]+n) for n in (trial,'2134','1742')]
    prior=reference('r6-2134-compare')
    baseline=json.loads((control/'footer174.json').read_bytes())['checked']
    result=audit(trial,64)
    footer=compare(64,trial)
    assert footer['match'] and footer['footer']==EXPECTED and not footer['delta']['pixels']
    assert result['visits']==23 and not result['restore']['pixels'] and result['signal']['coincident']>0
    assert result['frames']==42 and result['aac']==66 and result['guide']==12
    current=inspect(R8,list(frames()))
    assert current['receipt']=='3a38d1b13c641d0734f3818cfa2ed157a52f50d6abc8f71d9cc5e8e661de0909'
    a,b=[json.loads((path/'closed89.json').read_bytes()) for path in (control,installed)]
    assert a['pilot']==b['pilot'] and b['navi']['same_session'] and b['goodbye'] and b['exit_seen']
    assert [x['h264_sha256'] for x in a['ack']]==[x['h264_sha256'] for x in b['ack']]
    for s in (a,b):
        assert not s['saf']['pending'] and len(s['surfaces'])==42
        assert not any(s['capture'].get(k,0) for k in ('reset_discard_bytes','queued_bytes',
                                                        'output_errors','dropped_source_frames'))
    assert len(result['rgb'])==30 and result['rgb']==prior['checks']['rgb']
    assert result['rgb'].keys()==baseline['rgb'].keys()
    diff={}
    ticks={e['name']:e['tick'] for e in b['navi']['events']}
    for name,pin in result['rgb'].items():
        path='nav-'+name+'.png'
        with Image.open(control/path) as left,Image.open(old/path) as prev,Image.open(installed/path) as right:
            assert left.size==prev.size==right.size==(800,480)
            assert sha256(left.tobytes()).hexdigest()==baseline['rgb'][name]
            assert prev.tobytes()==right.tobytes() and sha256(right.tobytes()).hexdigest()==pin
            if pin!=baseline['rgb'][name]:
                delta=changes(left,right)
                assert list(delta['box'])==prior['actual'][name]['box']
                assert delta['pixels']==prior['actual'][name]['pixels']
                diff[name]=dict(**delta,tick=ticks[name])
    assert diff.keys()==prior['actual'].keys() and len(diff)==9
    return dict(trial=trial,physical=False,reference='1742',exact_screen_pass=False,
                expected_differences=['before','back'],actual=diff,identical_to_2134=30,
                motion=current,footer=footer,checks=result)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
