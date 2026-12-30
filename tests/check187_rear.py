"""Single-change PC64 control. Keep the original media95 artwork and full ingress."""
import json
import sys
from unittest.mock import patch
from check181_rear import (ROOT,CONTROL,KEY,TAG,STEPS,cam,live,scenarios,install,
                           FOOTER,NAV,MEDIA95,SOURCE89,audit)
from oasis92_preference import LocalThread


def overlay(image,parts,sectors,app,mode,proof):
    assert mode=='media95' and proof==dict(mode=mode,sectors=149463,
                                        source=SOURCE89,result=MEDIA95,untouched=124)
    assert app[cam.TARGET].hex()==MEDIA95 and len(app)==125
    ui=install(image,parts,sectors,app,profile=64)
    assert not ui['physical'] and ui['trial']==FOOTER[1] and ui['extra_sectors']==8
    return proof|dict(renderer=ui),app|{NAV:bytes.fromhex(FOOTER[1])}


if __name__=='__main__':
    n,=sys.argv[1:]
    if not (__debug__ and n.isdecimal() and n.isascii() and n.startswith('187') and
            LocalThread().masks()==(0xf00,4095) and scenarios.contact(KEY)==STEPS[0][1]):
        raise ValueError('new isolated control required')
    dest=ROOT/('rear'+n)
    assert dest.resolve()==dest and CONTROL.resolve(strict=True)==CONTROL
    dest.mkdir()
    with patch.object(cam,'overlay',overlay),patch.object(live,'ROOT',dest):
        scenarios.main(KEY)
    result=audit(dest/TAG,original_notice=True)
    with (dest/'rear187.json').open('x') as f:
        json.dump(result,f,indent=2)
    print('verified187',n,result['pc64']['first8'],flush=True)
