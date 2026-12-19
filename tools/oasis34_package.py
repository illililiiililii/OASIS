"""OASIS A006 PC test package with bounded user exit on both sides."""
from oasis30_cycle import A005_ROOT, A005_PINS, lab
from oasis33_package import PIN
from oasis32_av import DRIVER, NAV, NEW as PRIOR
from hashlib import sha256
from oasis30_package import (package, hashes, load, OEM, OFFICIAL, TARGET, assemble,
                             app_files, _without_rb)

ROOT = lab.WORK/'astra34/A006-PC-ONLY-HOLD'
NEW = {DRIVER: '2dc6ba88857119dc9717606fbf05885e4929b822884ecb5d6555dc048740416f',
       NAV: 'c6792de5b1c128fd247ec5d4ed40db05e24566c0689c85a680082d2ccf0b6a92'}


REAR = NEW | {DRIVER:'acfaec3fe3c1c6170209fd307e225d1a66958dfd0aafa28d6f064ebe6f3e2db6'}


def main():
    import sys
    if sys.argv[1:] not in ([], ['--rear']):
        raise ValueError('unknown variant')
    rear = bool(sys.argv[1:])
    changes = REAR if rear else NEW
    dest = ROOT.parent/'A006-REAR-PC-ONLY-HOLD' if rear else ROOT
    worker = 'probe9-worker' if rear else 'join-worker'
    if not __debug__:
        raise ValueError('Assertions required')
    stock = load(OEM/'GD13MY')
    base = load(A005_ROOT/'USB/GD13MY')
    for pair, pins in ((stock, OFFICIAL), (base, A005_PINS)):
        assert tuple(sha256(d).hexdigest() for d in pair) == pins
    original = dict(app_files(*stock))
    files = dict(app_files(*base))
    before = hashes(base)
    assert len(original) == 119 and len(files) == 122 and TARGET not in before
    assert before[DRIVER] == PIN and before[NAV] == PRIOR[NAV]
    for key, pin in changes.items():
        name, = (p for p in files if p.casefold() == key)
        assert name not in original
        data = (ROOT.parent/worker/name.split('/')[-1]).read_bytes()
        assert sha256(data).hexdigest() == pin
        files[name] = data
    patches = {k:v for k,v in files.items() if k in original and v != original[k]}
    extra = {k:v for k,v in files.items() if k not in original}
    assert len(patches) == 10 and len(extra) == 4
    full = assemble(*stock, original, patches, extra)
    expected = before | changes | {TARGET:hashes(stock)[TARGET]}
    assert hashes(full) == expected
    result = _without_rb(full, expected.copy())
    assert hashes(result) == before | changes
    package(dest, 'GD13MY.KOR.SOP.00.061.A006', result, expected, A005_PINS, changes)


if __name__ == '__main__':
    main()
