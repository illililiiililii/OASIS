"""Build the independent opt-in startup revision of OASIS A004 for PC trials."""
import os
from pathlib import Path
from hashlib import sha256
from oasis30_package import (package, hashes, load, OEM, OFFICIAL, TARGET, assemble,
                             app_files, _without_rb, lab)
from oasis30_cycle import A004_ROOT, A004_PINS
from oasis32_package import DRIVER, AFTER
from patch_gd13my_startup import a004_wake

DEST=A004_ROOT.parent/'A004-WAKE-PC-ONLY-HOLD'
MANAGER='/Application/uComH_New.exe'
WAKE='1a12e52d085ffe0b050eeccdac6b8b66e96ae5e126c08da776eefa0397928c45'


def build():
    if not __debug__: raise ValueError('Assertions required')
    stock=load(OEM/'GD13MY')
    base=load(A004_ROOT/'USB/GD13MY')
    for pair,pins in ((stock,OFFICIAL),(base,A004_PINS)):
        assert tuple(sha256(d).hexdigest() for d in pair)==pins
    original=dict(app_files(*stock))
    files=dict(app_files(*base))
    assert len(original)==119 and len(files)==122 and hashes(base)[DRIVER]==AFTER
    files[MANAGER]=a004_wake(original[MANAGER],files[MANAGER],Path(os.environ['GD13MY_HOME_CC']))
    assert sha256(files[MANAGER]).hexdigest()==WAKE
    patches={k:v for k,v in files.items() if k in original and v!=original[k]}
    extra={k:v for k,v in files.items() if k not in original}
    assert len(patches)==10 and len(extra)==4
    full=assemble(*stock,original,patches,extra)
    expected=hashes(base)|{TARGET:hashes(stock)[TARGET],MANAGER.lower():WAKE}
    assert hashes(full)==expected
    result=_without_rb(full,expected.copy())
    assert hashes(result)==hashes(base)|{MANAGER.lower():WAKE}
    package(DEST,'GD13MY.KOR.SOP.00.061.A004',result,expected,A004_PINS,{MANAGER.lower():WAKE})


if __name__=='__main__':
    build()
