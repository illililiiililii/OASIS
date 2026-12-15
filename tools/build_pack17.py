"""OASIS isolated navigation DLL, scalar DD callback only."""
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import build_ff10 as b

ROOT=Path(__file__).resolve().parents[1]
OUT=b.WORK/'oasis-pack17'
if __name__=='__main__':
    if sys.argv[1:] not in ([],['word'],['strip']):
        raise ValueError('expected word, strip or no arguments')
    word=sys.argv[1:]==["word"]
    strip=sys.argv[1:]==["strip"]
    if strip:
        OUT=b.WORK/"oasis-strip19"
    if word:
        OUT=b.WORK/'oasis-word17'
    with TemporaryDirectory(dir=b.WORK) as tmp:
        root=Path(tmp)
        src=root/'src/ce'
        shutil.copytree(ROOT/'src/ce',src)
        (root/'tests').mkdir()
        shutil.copy(ROOT/'tests/ff10_ce.inc',root/'tests')
        shutil.copy(ROOT/'tests/pack17.h',src)
        if word or strip:
            define = 'OASIS_WORD17' if word else 'OASIS_STRIP19'
            h=src/'pack17.h'
            h.write_text('#define '+define+' 1\n'+h.read_text())
        b.patch(src/'ce_aa_native_display.cpp',[
            ('#include "ce_aa_ddraw.h"', '#include "ce_aa_ddraw.h"\n#include "pack17.h"'),
            ('I30DdrawPack pack = nullptr;', 'I30DdrawPack pack = oasis_pack17;')])
        b.OUT=OUT
        b.build.ROOT=root
        b.compile_test('planar')
