"""Require the whole Home footer from the first AA-ready scanout and after map return."""
from hashlib import sha256
from PIL import Image
import json
import sys

from check111_controls import Controls,TAGS,ROOT,renderer,main
from check112_audit import audit,changes,fetch,home_target,map_match,unconnected
from check172_route import NEW

FOOT=(0,394,400,480)
EXPECTED='b59904a09c9878270000d3a5b35d10b9d11cef4e49c813d6e81123ace987da6d'


def compare(profile,n):
    folder,session,pics,_=fetch(profile,n)
    a=pics['home'].crop(FOOT)
    b=pics['visit22-home-return'].crop(FOOT)
    with Image.open(folder/'first-home100.png') as first:
        assert first.mode=='RGB' and first.size==(800,480) and first.copy()==pics['home']
    assert sha256(b.tobytes()).hexdigest()==EXPECTED
    assert map_match(pics['visit21-full-map'],unconnected())
    return dict(profile=profile,trial=n,footer=sha256(a.tobytes()).hexdigest(),
                match=home_target(pics['visit22-home-return'],pics['home']),delta=changes(a,b))


def evidence(n):
    baseline=compare(63,'1702')
    assert not baseline['match'] and baseline['delta']==dict(box=(0,53,400,86),pixels=12495)
    assert compare(63,'1701')['footer']==EXPECTED
    now=compare(64,n)
    assert now['match'] and now['footer']==EXPECTED and not now['delta']['pixels']
    report=audit(n,64)
    # The closed test clock and location are deterministic on this workload.
    assert report['rgb']['home']=='8c8d8a3686819595594f721e4eb53a254a07dc52de1c2597086b63aa7670d9a7'
    folder=ROOT/(TAGS[64]+n)
    current=json.loads((folder/'closed89.json').read_bytes())
    reference='1702' if n=='1742' else '1721'
    prior=json.loads((ROOT/(TAGS[63]+reference)/'closed89.json').read_bytes())
    for r in (current,prior):
        if n=='1742':
            assert 'aac172' not in r['renderer']
        else:
            assert r['renderer']['aac172']['sha256']==NEW and r['renderer']['aac172']['media_unchanged']
    for series,key in [('surfaces','sha256'),('ack','h264_sha256')]:
        assert len(current[series])==42 and [a[key] for a in current[series]]==[a[key] for a in prior[series]]
    assert report['visits']==23 and report['frames']==42 and report['aac']==66 and report['guide']==12
    return dict(before=baseline,after=now,matched_video_control=reference,checked=report)


if __name__=='__main__':
    n,=sys.argv[1:]
    tag=TAGS[64]+n
    if not __debug__ or not n.startswith('174') or not n.isascii() or not n.isdecimal() or (ROOT/tag).exists():
        raise ValueError('fresh PC64 overlay required')
    target,pin,_=renderer.FOOTER
    assert sha256(target.read_bytes()).hexdigest()==pin
    main(tag,'retire','stages',guest=Controls,home=True,renderer=64,route170=True,rotations172=n!='1742')
    result=evidence(n)
    with (ROOT/tag/'footer174.json').open('x') as f:
        json.dump(result,f,indent=2)
    print('verified174',n,flush=True)
