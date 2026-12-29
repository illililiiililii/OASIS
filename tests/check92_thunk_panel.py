"""Run the existing PC50 panel in its isolated process with only GLES dispatch changed."""
import json
import sys
from unittest.mock import patch

from check89_live import lab, v
from check92_panel import check
from check92_panel_report import ROOT, audit
from gd13my_software_gl import GuestGL


def trial(number):
    if not __debug__ or not number.isascii() or not number.isdecimal() or int(number)<3:
        raise ValueError('fresh panel required')
    renderers=[]
    def create(guest,nav,**kwargs):
        if renderers or nav!=lab.NAV or kwargs!={'backend':'auto'} or guest.phone_port.phone is not None:
            raise ValueError('one isolated navigation instance required')
        result=GuestGL(guest,nav,compact_hooks=True,**kwargs)
        renderers.append(result)
        return result
    assert v.GuestGL is GuestGL
    with patch.object(v,'GuestGL',create):
        check(number)
    renderer,=renderers
    assert renderer.swaps>0 and 22 in renderer.logged and all(type(n) is int for n in renderer.logged)
    result=audit(number)
    with (ROOT/('panel'+number)/'compact92.json').open('x') as out:
        json.dump(dict(source=result['source'],groups=1,imports=53,swaps=renderer.swaps,
                       ready=renderer.ready_swaps,ordinals=sorted(renderer.logged)),out,indent=2)


if __name__=='__main__':
    trial(*sys.argv[1:])
