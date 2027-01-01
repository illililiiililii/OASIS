"""R15 PC trace. Diagnose differences while retaining the failed 1742 verdict."""
from hashlib import sha256
import json
from PIL import Image

from check174_route import audit,compare,changes,EXPECTED
from check_a011_clock_pixels import readback,FACES,STEPS,BASE
from check_a011_clock_return import elapsed
from check_a011_controls import R15,TRIALS
from check_a011_motion import inspect,ROOT,TAGS,frames
from check_a011_handoff import reference
from check194_route import evidence

PIN='3d29f3eadb56b4748314b4ad3408672b5f53488628d7b131f1358f1f855f9e2f'


def report():
    if not __debug__:raise ValueError('checks required')
    n=TRIALS[R15][1]
    assert n=='2244'
    try:
        evidence(n,menu_a011=True)
    except AssertionError:
        pass
    else:
        raise AssertionError('only the recorded rejection is admissible')
    folder=ROOT/(TAGS[64]+n)
    clock=elapsed(json.loads((folder/'clock89.json').read_bytes()))
    result=audit(n,64)
    footer=compare(64,n)
    assert footer['match'] and footer['footer']==EXPECTED and not footer['delta']['pixels']
    assert result['visits']==23 and not result['restore']['pixels'] and result['signal']['coincident']>0
    assert result['frames']==42 and result['aac']==66 and result['guide']==12
    original=json.loads((ROOT/(TAGS[64]+'1742')/'footer174.json').read_bytes())['checked']['rgb']
    prior,faces=readback('1742',BASE,original)
    current,now=readback(n,PIN,result['rgb'])
    assert original.keys()==result['rgb'].keys()
    older=reference('r13-2226-compare')
    legacy=older['checks']['rgb']
    prior13,faces13=readback('2226',older['motion']['receipt'],legacy)
    assert original.keys()==legacy.keys()
    differences=[k for k,v in result['rgb'].items() if legacy[k]!=v]
    assert differences==['visit21-full-map','visit22-home-return','granted']
    for name in differences:
        with Image.open(prior13/('nav-'+name+'.png')) as a, Image.open(current/('nav-'+name+'.png')) as b:
            x,y,u,v=changes(a,b)['box']
            l,t,r,h=FACES[STEPS[name]][0]
            assert l<=x<u<=r and t<=y<v<=h and faces13[name]['time']!=now[name]['time']
    actual={}
    for name,pin in result['rgb'].items():
        file='nav-'+name+'.png'
        with Image.open(prior/file) as a, Image.open(current/file) as b:
            for im,expected in ((a,original[name]),(b,pin)):
                assert im.mode=='RGB' and im.size==(800,480) and sha256(im.tobytes()).hexdigest()==expected
            if original[name]==pin:continue
            delta=actual[name]=changes(a,b)
            if name in STEPS:
                x,y,u,v=delta['box']
                left,top,right,bottom=FACES[STEPS[name]][0]
                assert left<=x<u<=right and top<=y<v<=bottom and faces[name]['time']!=now[name]['time']
    assert set(actual)==STEPS.keys()|{'before','back'}
    base,s=[json.loads((p/'closed89.json').read_bytes()) for p in (prior,current)]
    assert base['pilot']==s['pilot'] and s['stop']=='guest_stopped'
    assert [a['h264_sha256'] for a in s['ack']]==[a['h264_sha256'] for a in base['ack']]
    assert not s['saf']['pending'] and not any(s['capture'].get(k,0) for k in
        ('reset_discard_bytes','queued_bytes','output_errors','dropped_source_frames'))
    ref=list(frames())
    assert len(ref)==42
    motion=inspect(R15,ref)
    assert motion['receipt']==PIN
    tuner=inspect(R15,ref,tuner=True)
    return dict(trial=n,reference='1742',exact_screen_pass=False,clock_changes=7,
                reference_faces=faces,observed_faces=now,actual=actual,identical_to_2226=30-len(differences),
                clock_differences_2226=differences,
                motion=motion,tuner_motion=tuner,clock=clock,rgb=result['rgb'],
                visits=result['visits'],restore=result['restore'],toggle=result['toggle_change'],
                signal=result['signal'],physical=False,phone=False,release=False)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
