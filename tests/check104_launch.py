"""Run a single isolated guidance-only peer. No physical transport."""
import sys
from unittest.mock import patch

from check100_trace import ROOT,TRACE,renderer,main
from check104_external import TAG,ExternalHome


def run(n,*,control=False):
    prefix=TAG+'Control' if control else TAG
    if not __debug__ or not n.isascii() or not n.isdecimal() or (ROOT/(prefix+n)).exists():
        raise ValueError('fresh numbered isolated run required')
    with patch.dict(renderer.PROFILES,{56:TRACE}):
        main(prefix+n,'retire','stages',guest=ExternalHome,home=True,renderer=56)


if __name__=='__main__':
    args=sys.argv[1:]
    control=args[:1]==['control']
    n,=args[1:] if control else args
    run(n,control=control)
