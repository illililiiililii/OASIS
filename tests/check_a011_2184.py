"""Characterize R11 through R13 menu differences without overriding the original 1742 verdict."""
from hashlib import sha256
import json
import sys
from PIL import Image

from check174_route import audit,compare,changes,EXPECTED
from check_a011_motion import ROOT,TAGS,frames,inspect,R8,R11,R12,R13,DRAINED,MIX,WAVE,TRIALS
from check_a011_handoff import reference


def report():
    if not __debug__ or sys.argv[1:] not in ([],['--r12'],['--r13'],['--clock2226'],['--media-head'],['--full-mix'],['--mix-wave']):raise ValueError('fixed menu recordings only')
    version={():R11,('--r12',):R12,('--r13',):R13,('--clock2226',):R13,('--media-head',):DRAINED,('--full-mix',):MIX,('--mix-wave',):WAVE}[tuple(sys.argv[1:])]
    prior=reference('r8-2154-compare')
    isolated=sys.argv[1:]==['--clock2226']
    if isolated:
        from check_a011_clock_return import rejected_clock,observe
        trial=rejected_clock(ROOT)
        receipt=observe()
        assert receipt==reference('r13-2226-clock') and receipt['trial']==trial
    else:
        trial=TRIALS[version][1]
    installed,old,control=[ROOT/(TAGS[64]+n) for n in (trial,'2154','1742')]
    original=json.loads((control/'footer174.json').read_bytes())['checked']
    reference_frames=list(frames())
    assert len(reference_frames)==42 and inspect(R8,reference_frames)==prior['motion']
    if version in (R12,R13,DRAINED,MIX,WAVE):
        assert inspect(R11,reference_frames)==reference('r11-2184-compare')['motion']
    if version in (R13,DRAINED,MIX,WAVE):
        baseline=reference('r12-2194-compare')
        assert inspect(R12,reference_frames)==baseline['motion']
    current=receipt['motion'] if isolated else inspect(version,reference_frames)
    result=audit(trial,64)
    footer=compare(64,trial)
    assert footer['match'] and footer['footer']==EXPECTED and not footer['delta']['pixels']
    assert result['visits']==23 and not result['restore']['pixels'] and result['signal']['coincident']>0
    assert result['frames']==42 and result['aac']==66 and result['guide']==12
    a,b=[json.loads((p/'closed89.json').read_bytes()) for p in (control,installed)]
    assert a['pilot']==b['pilot']
    assert [x['h264_sha256'] for x in a['ack']]==[x['h264_sha256'] for x in b['ack']]
    for r in (a,b):
        assert not r['saf']['pending'] and len(r['surfaces'])==42
        assert all(s['x']==i*11 and s['ok'] for i,s in enumerate(r['surfaces']))
        assert not any(r['capture'].get(k,0) for k in ('reset_discard_bytes','queued_bytes',
                                                      'output_errors','dropped_source_frames'))
    if isolated:
        for ack,surface,(wire,screen) in zip(b['ack'],b['surfaces'],reference_frames,strict=True):
            assert ack['h264_sha256']==wire and surface['sha256']==screen
    assert len(result['rgb'])==30
    assert result['rgb'].keys()==original['rgb'].keys()==prior['checks']['rgb'].keys()
    if version in (R13,DRAINED,MIX,WAVE):
        assert result['rgb']==baseline['checks']['rgb']
    actual={}
    changed={}
    for name,pin in result['rgb'].items():
        file='nav-'+name+'.png'
        with Image.open(control/file) as first,Image.open(old/file) as prev,Image.open(installed/file) as new:
            assert first.size==prev.size==new.size==(800,480)
            for im,expected in ((first,original['rgb'][name]),(prev,prior['checks']['rgb'][name]),(new,pin)):
                assert im.mode=='RGB' and sha256(im.tobytes()).hexdigest()==expected
            if first.tobytes()!=new.tobytes():actual[name]=changes(first,new)
            if prev.tobytes()!=new.tobytes():changed[name]=changes(prev,new)
    # This is for triage only. An exact match must use check194_route.evidence.
    assert list(actual)!=['before','back']
    return dict(trial=trial,physical=False,reference='1742',exact_screen_pass=False,
                expected_differences=['before','back'],actual=actual,changed_since_2154=changed,
                identical_to_2154=30-len(changed),motion=current,footer=footer,checks=result)


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
