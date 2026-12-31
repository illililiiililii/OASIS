"""R12 plus timeout spacing. Verify public binding, component sizes and callback recovery."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from check_a011_pair import R12,verify_handoff,a011_receiver,checksum,sizing12
from check_a011_handoff import reference
from check_a011_return_limit import boundary
from check_a011_usb_return import exercise,emu
from oasis_a011_receiver import UNIT,SPACED_PROJECTION,DRAINED_PROJECTION,CONTACT_PROJECTION,QUEUE,MIX_COMPOSED


def run():
    if not __debug__ or sys.argv[1:] not in ([],['--media-head'],['--boundary'],['--full-mix']):raise ValueError('fixed isolated build')
    media=sys.argv[1:]==['--media-head']
    contact=sys.argv[1:]==['--boundary']
    source=CONTACT_PROJECTION if contact else DRAINED_PROJECTION if media else SPACED_PROJECTION
    mixing=sys.argv[1:]==['--full-mix']
    if mixing:source=MIX_COMPOSED
    base=sizing12()
    modules,checks=a011_receiver(handoff=True,r7=True,r8=True,r9=True,swipe=True,retry=True,
                                  display_retry=True,retry_read=True,wave_open=True,
                                  version_return=True,space_read=not (media or contact or mixing),media_head=media,
                                  contact_return=contact,full_mix=mixing)
    assert checks['identity']=='A010 public binding'
    assert not any(checks[k] for k in ('installed','physical','release'))
    assert len(checks['usb_cases'])==26 and checks['controls']==10
    assert checks['composition']==base['sources']|{(QUEUE if mixing else UNIT):source}
    verify_handoff(modules['i30nav.dll'],R12)
    pins={k:checksum(v) for k,v in modules.items()}
    assert pins.keys()==base['modules'].keys()
    assert {k for k,v in pins.items() if v!=base['modules'][k]}=={'i30usb.dll'}
    sizes={k:len(v) for k,v in modules.items()}
    assert sizes==checks['sizes']
    ref=reference('r12-usb-return')
    with TemporaryDirectory(prefix='r12-ui-') as temp, \
         patch.object(emu,'FORMAT',Path(os.environ['GD13MY_HOME_EXPORTS'])):
        path=Path(temp)/'i30usb.dll'
        with path.open('xb') as out:out.write(modules[path.name])
        path.with_name('abi.json').write_text(json.dumps({path.name:dict(aoa_manufacturer='Hyundai')}))
        assert path.read_bytes()==modules[path.name]
        rows=exercise(path)
        assert all(ref[k]==v for k,v in rows.items())
        assert boundary(path,True)==ref['deadlines']
    return dict(physical=False,installed=False,release=False,staged=False,usb=26,controls=10,
                return_checks=len(ref['deadlines']),receiver=pins['i30usb.dll'],sizes=sizes,
                delta=sizes['i30usb.dll']-base['sizes']['i30usb.dll'],source=source)


if __name__=='__main__':
    print(json.dumps(run(),indent=2,allow_nan=False))
