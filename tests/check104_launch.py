"""Run a single isolated guidance-only peer. No physical transport."""
import sys
from unittest.mock import patch

from check100_trace import ROOT,TRACE,renderer,main
from check104_external import TAG,ExternalHome


def run(n,*,control=False,worker=False,waiting=False):
    if control and (worker or waiting):
        raise ValueError('do not mix the load control and worker')
    if worker and worker not in ('Worker','Packed'):
        raise ValueError('unknown worker')
    prefix=TAG+('Wait' if waiting else '')+('Control' if control else worker or '')
    if not __debug__ or not n.isascii() or not n.isdecimal() or (ROOT/(prefix+n)).exists():
        raise ValueError('fresh numbered isolated run required')
    with patch.dict(renderer.PROFILES,{56:TRACE}):
        main(prefix+n,'retire','stages',guest=ExternalHome,home=True,renderer=56)


if __name__=='__main__':
    args=sys.argv[1:]
    waiting=args[:1]==['wait']
    if waiting:
        args=args[1:]
    control=args[:1]==['control']
    worker=next((s for s in ('Worker','Packed') if args[:1]==[s.lower()]),False)
    n,=args[1:] if control or worker else args
    run(n,control=control,worker=worker,waiting=waiting)
