"""OASIS isolated navigation DLL, scalar DD callback only."""
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import build_ff10 as b

ROOT=Path(__file__).resolve().parents[1]
OUT=b.WORK/'oasis-pack17'
if __name__=='__main__':
    if sys.argv[1:] not in ([],['word']):
        raise ValueError('expected word or no arguments')
    word=len(sys.argv)>1
    if word:
        OUT=b.WORK/'oasis-word17'
    with TemporaryDirectory(dir=b.WORK) as tmp:
        root=Path(tmp)
        src=root/'src/ce'
        shutil.copytree(ROOT/'src/ce',src)
        (root/'tests').mkdir()
        shutil.copy(ROOT/'tests/ff10_ce.inc',root/'tests')
        shutil.copy(ROOT/'tests/pack17.h',src)
        if word:
            b.patch(src/'pack17.h',[('#ifndef OASIS_WORD17','#define OASIS_WORD17 1\n#ifndef OASIS_WORD17')])
        b.patch(src/'ce_aa_native_display.cpp',[
            ('#include "ce_aa_ddraw.h"', '#include "ce_aa_ddraw.h"\n#include "pack17.h"'),
            ('I30DdrawPack pack = nullptr;', 'I30DdrawPack pack = oasis_pack17;')])
        b.OUT=OUT
        b.build.ROOT=root
        b.compile_test('planar')
