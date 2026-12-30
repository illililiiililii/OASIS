"""PC55 pending preference. Closed synthetic session only, never connects a phone."""
from hashlib import sha256
import json
import sys
from unittest.mock import patch
from PIL import Image, ImageChops
from check97_route_session import TAG as PRIOR, ROOT, Switch, renderer, main, verify
from check96_card_disk import check
from check98_route_evidence import inspect
from check96_route_session import NEXT, NEXT_TAG as TAG


def audit(n):
    # Keep PC54's original control frames, TLS, ACK and timing criteria.
    result = verify(n,next_connection=True)
    old = inspect()
    folder = ROOT/(TAG+n)
    clock = json.loads((folder/'clock89.json').read_bytes())
    assert clock['discovery'] and not clock['terminal_time_error']
    ((ticks,utc),) = clock['elapsed_utc_ms']
    assert abs(ticks-utc)<=2000
    name = 'visit11-media'
    with Image.open(folder/('nav-'+name+'.png')) as now, Image.open(
            ROOT/(PRIOR+'3')/('nav-'+name+'.png')) as before:
        assert sha256(before.tobytes()).hexdigest() == old['images'][name]
        assert sha256(now.tobytes()).hexdigest() == result['rgb'][name]
        x,y,r,b = ImageChops.difference(before,now).getbbox()
        assert 529<x<r<757 and 337<y<b<401
    return dict(**result,pending_change=[x,y,r,b],clock=clock,requires_visual_review=True)


if __name__=='__main__':
    action,n = sys.argv[1:]
    if not __debug__ or not n.isascii() or not n.isdecimal():
        raise ValueError('numbered private CE session required')
    if action=='preflight':
        check(next_connection=True)
    elif action=='audit':
        print(json.dumps(audit(n),indent=2))
    elif action=='run' and not (ROOT/(TAG+n)).exists():
        with patch.dict(renderer.PROFILES,{55:NEXT}):
            main(TAG+n,'retire','stages',guest=Switch,home=True,renderer=55)
    else:
        raise ValueError('invalid or occupied trial')
