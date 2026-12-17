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


def rebuild():
    stock = load(OEM/'GD13MY')
    prior = load(A002/'USB/GD13MY')
    for pair, pins in ((stock, OFFICIAL), (prior, PINS)):
        assert tuple(sha256(b).hexdigest() for b in pair) == pins
    original = dict(app_files(*stock))
    members = dict(app_files(*prior))
    before = hashes(prior)
    assert len(original) == 119 and len(members) == len(before) == 122
    assert before[DLL] == OLD and TARGET not in before
    missing, = original.keys() - members.keys()
    assert missing.casefold() == TARGET
    patches = {k:v for k,v in members.items() if k in original and v != original[k]}
    extra = {k:v for k,v in members.items() if k not in original}
    assert len(patches) == 10 and len(extra) == 4
    key, = (k for k in extra if k.casefold() == DLL)
    extra[key] = (Path(__file__).resolve().parents[1]/'build/astra30-fix/i30ddraw.dll').read_bytes()
    assert sha256(extra[key]).hexdigest() == PROVIDER
    full = assemble(*stock, original, patches, extra)
    expected = before | {DLL: PROVIDER, TARGET: hashes(stock)[TARGET]}
    assert hashes(full) == expected
    result = _without_rb(full, expected.copy())
    assert hashes(result) == (before | {DLL: PROVIDER})
    return result, expected


def main():
    if not __debug__ or DEST.resolve() != DEST or disk_usage(lab.WORK).free < 20*1024**3:
        raise ValueError('Requires local scratch, assertions and 20 GiB headroom')
    result, expected = rebuild()
    DEST.mkdir()
    archive = DEST/'archive'
    archive.mkdir()
    for name, data in zip(ARCHIVE_NAMES, result, strict=True):
        (archive/name).write_bytes(data)
    for name, data in derive(OEM, archive).items():
        (archive/name).write_bytes(data)
    usb = DEST/'USB'
    usb.mkdir()
    files = stage_install(usb, OEM, inventory(OEM), archive, DEST)
    assert len(files) == verify_copy(usb, files) == 44
    manifest = DEST/'manifest.json'
    manifest.write_bytes(json.dumps({'files':files}, indent=2).encode())
    (DEST/'installed.json').write_bytes(json.dumps(expected, indent=2).encode())
    report = dict(label='GD13MY.KOR.SOP.00.061.A003', status='PC-ONLY-HOLD',
                  base=PINS, changed={DLL:PROVIDER}, retained={TARGET:expected[TARGET]},
                  archive={name:digest(usb/'GD13MY'/name) for name in ARCHIVE_NAMES},
                  manifest=digest(manifest), files=len(files))
    (DEST/'candidate.json').write_text(json.dumps(report, indent=2))
    print(json.dumps(report))


if __name__ == '__main__':
    main()
