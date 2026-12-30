"""Compare SW copy-time preemption candidate with the same PC64 control, no camera injection."""
from hashlib import sha256
import json
import sys
from check174_route import ROOT,TAGS,Controls,main,renderer,audit,compare,EXPECTED


def evidence(n):
    folder=ROOT/(TAGS[64]+n)
    control=ROOT/(TAGS[64]+'1742')
    r=audit(n,64)
    original=json.loads((control/'footer174.json').read_bytes())['checked']
    now=compare(64,n)
    assert now['match'] and now['footer']==EXPECTED and not now['delta']['pixels']
    assert r['rgb']==original['rgb'] and r['visits']==23 and r['frames']==42
    assert r['aac']==66 and r['guide']==12 and r['restore']['pixels']==0
    prior,current=[json.loads((p/'closed89.json').read_bytes()) for p in (control,folder)]
    assert 'aac172' not in prior['renderer']
    assert current['renderer']==prior['renderer']|{'copy173':True}
    assert current['pilot']==prior['pilot']
    for series,key in [('surfaces','sha256'),('ack','h264_sha256')]:
        assert len(current[series])==42 and [a[key] for a in current[series]]==[a[key] for a in prior[series]]
    for s in (prior,current):
        assert not any(s['capture'].get(k,0) for k in ('reset_discard_bytes','queued_bytes',
                                                        'output_errors','dropped_source_frames'))
    return dict(trial=n,reference='1742',camera_injected=False,physical=False,
                same_pictures=len(r['rgb']),footer=now,checked=r)


if __name__=='__main__':
    n,=sys.argv[1:]
    tag=TAGS[64]+n
    if not __debug__ or not n.startswith('177') or not n.isascii() or not n.isdecimal() or (ROOT/tag).exists():
        raise ValueError('fresh PC64 overlay required')
    target,pin,_=renderer.FOOTER
    assert sha256(target.read_bytes()).hexdigest()==pin
    main(tag,'retire','stages',guest=Controls,home=True,renderer=64,route170=True,copy173=True)
    result=evidence(n)
    with (ROOT/tag/'route177.json').open('x') as f:
        json.dump(result,f,indent=2)
    print('verified177',n,flush=True)
