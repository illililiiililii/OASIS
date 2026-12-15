"""OASIS isolated scalar staging trial. No guest or hardware target."""
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import build_ff10 as old

ROOT=Path(__file__).resolve().parents[1]
OUT=old.WORK/'oasis-ff16'

if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in (['planar'],['fallback15g']):
        raise ValueError('use planar or fallback15g')
    with TemporaryDirectory(dir=old.WORK) as tmp:
        root=Path(tmp)
        shutil.copytree(ROOT/'src/ce',root/'src/ce')
        (root/'tests').mkdir()
        source=(ROOT/'tests/ff10_ce.inc').read_text()
        start=source.index('static int ff10_copy(')
        end=source.index('int ff10_present_packet(',start)
        source=source[:start]+(ROOT/'tests/ff16.inc').read_text()+'\n'+source[end:]
        (root/'tests/ff10_ce.inc').write_text(source)
        shutil.copy(ROOT/'tests/replay_fallback15.inc',root/'tests')
        old.OUT=OUT
        old.build.ROOT=root
        old.compile_test(sys.argv[1])
