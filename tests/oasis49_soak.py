"""Repeated motion GOP with authenticated ping and mixed audio per video AU."""
from pathlib import Path
from tempfile import TemporaryDirectory
from oasis48_overlap import measure, Paced, DEPS, run


def trial(dll,creds,ctx,frames):
    measure(dll,creds,ctx,Paced,cycles=100)


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    with TemporaryDirectory(prefix='soak49-') as tmp:
        run(Path(tmp),DEPS,True,candidate=trial,dev49=True)
