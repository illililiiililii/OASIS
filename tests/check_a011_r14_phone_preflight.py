"""Offline only. Separate an R14 payload from a provisioned physical-phone setup."""
import json
import sys
from check_a011_readback import R14, PROFILES, check, record, folder, read, app_files
from check_a011_r14 import DRIVER, PIN, OWNER, checksum
from oasis88_package import DYNAMIC


def audit():
    if not __debug__ or sys.argv[1:]:
        raise ValueError('fixed PC R14 inventory only')
    # oasis90_fast.enroll validates this prerequisite before staging a PC driver.
    prerequisite, = [v for p, v in DYNAMIC.items() if p.name == 'i30usb.dll']
    assert prerequisite != PIN
    names = ['i30-aare-client' + suffix + '.' + fmt
             for suffix in ('', '-key') for fmt in ('der', 'pem')]
    results = {}
    for profile in PROFILES:
        stock, final = check(profile, R14)
        spec = record(profile, R14)
        pair = read(folder(profile, R14)/'USB/GD13MY', tuple(spec['archive']))
        raw, = [v for k, v in app_files(*pair) if k.casefold() == DRIVER]
        assert checksum(raw) == final[DRIVER] == PIN and raw.count(OWNER) == 1
        required = [n for n in names if n.encode('utf-16le') in raw]
        assert required == names
        paths = {'/application/navi/' + n for n in names}
        assert not paths.intersection(stock) and not paths.intersection(final)
        results[profile] = dict(stock=len(stock), installed=len(final),
                                identity_path_references=len(required), identity_files=0)
    return dict(version=R14, physical=False, release=False, phone_session=False,
                driver=PIN, desktop_prerequisite=prerequisite, desktop_compatible=False,
                profiles=results)


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
