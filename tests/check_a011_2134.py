"""Preserve a failed exact-screen comparison. Never replace check194_route.evidence."""
import json
from hashlib import sha256
from PIL import Image
from check_a011_motion import inspect,frames,ROOT,TAGS,R4,R6
from check174_route import audit,compare,changes,EXPECTED


def report():
    if not __debug__:
        raise ValueError('strict diagnostics only')
    folder=ROOT/(TAGS[64]+'2134')
    control=ROOT/(TAGS[64]+'1742')
    ref=list(frames())
    pair=[inspect(v,ref) for v in (R4,R6)]
    assert pair[1]['receipt']=='c124a53fae9322c275cb48337dfc575592166967839d04d8332bf2a711b12f47'
    r=audit('2134',64)
    footer=compare(64,'2134')
    assert footer['match'] and footer['footer']==EXPECTED and not footer['delta']['pixels']
    assert r['visits']==23 and r['signal']['coincident']>0 and not r['restore']['pixels']
    earlier=json.loads((control/'footer174.json').read_bytes())['checked']
    a,b=[json.loads((p/'closed89.json').read_bytes()) for p in (control,folder)]
    assert a['pilot']==b['pilot']
    assert [e['h264_sha256'] for e in a['ack']]==[e['h264_sha256'] for e in b['ack']]
    for s in (a,b):
        assert not s['saf']['pending'] and len(s['surfaces'])==42
        assert not any(s['capture'].get(k,0) for k in ('reset_discard_bytes','queued_bytes',
                                                        'output_errors','dropped_source_frames'))
    assert r['rgb'].keys()==earlier['rgb'].keys() and len(r['rgb'])==30
    delta={}
    ticks={e['name']:e['tick'] for e in b['navi']['events']}
    for name,pin in earlier['rgb'].items():
        if r['rgb'][name]==pin:continue
        path='nav-'+name+'.png'
        with Image.open(control/path) as left, Image.open(folder/path) as right:
            assert sha256(left.tobytes()).hexdigest()==pin
            assert sha256(right.tobytes()).hexdigest()==r['rgb'][name]
            delta[name]=dict(**changes(left,right),tick=ticks[name],prior=pin,current=r['rgb'][name])
    assert list(delta)!=['before','back']
    return dict(trial='2134',reference='1742',exact_screen_pass=False,
                expected_differences=['before','back'],actual=delta,
                motion=pair,footer=footer,checks=r)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
