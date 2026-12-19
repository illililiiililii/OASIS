"""Build OASIS A004 with the four-slot output and bounded pointer history."""
from hashlib import sha256
from oasis30_package import (package, hashes, load, OEM, OFFICIAL, TARGET, assemble,
                             app_files, _without_rb)
from oasis30_cycle import WAKE_ROOT, WAKE_PINS
from oasis32_package import DRIVER, AFTER

ROOT = WAKE_ROOT.parent / 'A004-AV-PC-ONLY-HOLD'
NAV = '/application/navi/i30nav.dll'
OLD = '110f2e6ce07fe35ab54cf10974cbf9e62c065b7c14143604145c39d53ea0cba9'
NEW = {DRIVER: '80bc57d91c884b3a40fba98cfcbb93f4cedccc3411f104c75a9c58f59756e895',
       NAV: '8bcb50e64b0b2d739f36ead3fd78e542684c15acbfadc2eb5ba0abf21870c399'}


def main():
    if not __debug__:
        raise ValueError('Assertions required')
    stock = load(OEM/'GD13MY')
    base = load(WAKE_ROOT/'USB/GD13MY')
    for pair, pins in ((stock, OFFICIAL), (base, WAKE_PINS)):
        assert tuple(sha256(d).hexdigest() for d in pair) == pins
    original = dict(app_files(*stock))
    files = dict(app_files(*base))
    before = hashes(base)
    assert len(original) == 119 and len(files) == 122 and TARGET not in before
    assert before[DRIVER] == AFTER and before[NAV] == OLD
    for key, pin in NEW.items():
        name, = (p for p in files if p.casefold() == key)
        assert name not in original
        data = (ROOT.parent/'mix5-worker'/name.split('/')[-1]).read_bytes()
        assert len(data) == len(files[name]) and sha256(data).hexdigest() == pin
        files[name] = data
    patches = {k:v for k,v in files.items() if k in original and v != original[k]}
    extra = {k:v for k,v in files.items() if k not in original}
    assert len(patches) == 10 and len(extra) == 4
    full = assemble(*stock, original, patches, extra)
    expected = before | NEW | {TARGET:hashes(stock)[TARGET]}
    assert hashes(full) == expected
    result = _without_rb(full, expected.copy())
    assert hashes(result) == before | NEW
    package(ROOT, 'GD13MY.KOR.SOP.00.061.A004', result, expected, WAKE_PINS, NEW)


if __name__ == '__main__':
    main()
