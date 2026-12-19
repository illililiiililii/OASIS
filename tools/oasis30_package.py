"""Build an offline, non-deployable A003 overlay regression candidate."""
from hashlib import sha256
import json
from pathlib import Path
from shutil import disk_usage

from av10_keep import OEM, OFFICIAL, TARGET, load, hashes, _without_rb, ARCHIVE_NAMES
from build_gd13my_app_archive import app_files, assemble
from build_gd13my_bench_metadata import derive
from stage_gd13my_media import stage_install, inventory, verify_copy, digest
from oasis30_cycle import ROOT as A002, PINS, lab

DEST = lab.WORK / 'astra30/A003-PC-ONLY-HOLD'
PROVIDER = '728e5ec7007708b1f33d00d3c7d8ee83a9a9244c916a7ce2d71bb3eaad7e4bc3'
OLD = '8305e3c3b9addfbee2c45b101542d10522882b13876356d897f194eb092c0b41'
DLL = '/application/navi/i30ddraw.dll'


def rebuild(root=A002, pins=PINS, dll=DLL, old=OLD, provider=PROVIDER, binary=None):
    stock = load(OEM/'GD13MY')
    prior = load(root/'USB/GD13MY')
    for pair, pins in ((stock, OFFICIAL), (prior, pins)):
        assert tuple(sha256(b).hexdigest() for b in pair) == pins
    original = dict(app_files(*stock))
    members = dict(app_files(*prior))
    before = hashes(prior)
    assert len(original) == 119 and len(members) == len(before) == 122
    assert before[dll] == old and TARGET not in before
    missing, = original.keys() - members.keys()
    assert missing.casefold() == TARGET
    patches = {k:v for k,v in members.items() if k in original and v != original[k]}
    extra = {k:v for k,v in members.items() if k not in original}
    assert len(patches) == 10 and len(extra) == 4
    key, = (k for k in extra if k.casefold() == dll)
    if binary is None:
        binary = Path(__file__).resolve().parents[1]/'build/astra30-fix/i30ddraw.dll'
    extra[key] = binary.read_bytes()
    assert sha256(extra[key]).hexdigest() == provider
    full = assemble(*stock, original, patches, extra)
    expected = before | {dll: provider, TARGET: hashes(stock)[TARGET]}
    assert hashes(full) == expected
    result = _without_rb(full, expected.copy())
    assert hashes(result) == (before | {dll: provider})
    return result, expected


def package(dest, label, result, expected, pins, changed):
    if not __debug__ or dest.resolve() != dest or disk_usage(lab.WORK).free < 20*1024**3:
        raise ValueError('Requires local scratch, assertions and 20 GiB headroom')

    dest.mkdir()
    archive = dest/'archive'
    archive.mkdir()
    for name, data in zip(ARCHIVE_NAMES, result, strict=True):
        (archive/name).write_bytes(data)
    for name, data in derive(OEM, archive).items():
        (archive/name).write_bytes(data)
    usb = dest/'USB'
    usb.mkdir()
    files = stage_install(usb, OEM, inventory(OEM), archive, dest)
    assert len(files) == verify_copy(usb, files) == 44
    manifest = dest/'manifest.json'
    manifest.write_bytes(json.dumps({'files':files}, indent=2).encode())
    (dest/'installed.json').write_bytes(json.dumps(expected, indent=2).encode())
    report = dict(label=label, status='PC-ONLY-HOLD',
                  base=pins, changed=changed, retained={TARGET:expected[TARGET]},
                  archive={name:digest(usb/'GD13MY'/name) for name in ARCHIVE_NAMES},
                  manifest=digest(manifest), files=len(files))
    (dest/'candidate.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report))


if __name__ == '__main__':
    package(DEST, 'GD13MY.KOR.SOP.00.061.A003', *rebuild(), PINS, {DLL:PROVIDER})
