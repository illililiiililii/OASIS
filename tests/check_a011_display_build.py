"""Check the public receiver in temporary storage. No kit or media writes."""
import json
import sys

from check_a011_pair import a011_receiver,checksum,verify_handoff,R10
from check_a011_r10_pressure import reference


def compare():
    if not __debug__ or sys.argv[1:]:
        raise ValueError('fixed PC comparison')
    baseline=reference('r10-sizing')
    modules,checks=a011_receiver(handoff=True,r7=True,r8=True,r9=True,swipe=True,
                                 retry=True,display_retry=True)
    assert checks['identity']=='A010 public binding'
    assert not any(checks[k] for k in ('physical','release','installed'))
    assert len(checks['usb_cases'])==26 and checks['controls']==10
    verify_handoff(modules['i30nav.dll'],R10)
    hashes={k:checksum(v) for k,v in modules.items()}
    assert hashes.keys()==baseline['modules'].keys()
    assert {k for k,v in hashes.items() if v!=baseline['modules'][k]}=={'i30usb.dll'}
    assert checks['sizes']=={k:len(v) for k,v in modules.items()}
    for name in ('guide-display','display-wrap','yield-rear'):
        trial=reference('r10-'+name)
        assert trial['composition']==checks['composition']
        assert trial['usb_cases']==checks['usb_cases']
    return dict(physical=False,installed=False,release=False,staged=False,
                sizes=checks['sizes'],modules=hashes,sources=checks['composition'],
                controls=checks['controls'],usb=len(checks['usb_cases']))


if __name__=='__main__':
    print(json.dumps(compare(),indent=2,allow_nan=False))
