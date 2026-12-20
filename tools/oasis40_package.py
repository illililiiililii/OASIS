"""A008, software decoding only. Build on D: for offline PC qualification."""
from hashlib import sha256
import json
import sys
from pathlib import Path

from oasis30_cycle import UTC_ROOT, UTC_MANIFEST, UTC_PINS, lab
from oasis30_package import (DLL, PROVIDER, package, hashes, load, OEM, OFFICIAL, TARGET,
                             assemble, app_files, _without_rb)
from oasis32_av import DRIVER, NAV
from oasis34_package import REAR
from oasis35_package import PIN

ROOT = lab.WORK / 'astra40'
DEST = ROOT / 'A008-PC-ONLY-HOLD'
WORKER = ROOT / 'gap-worker'
DD = Path(__file__).resolve().parents[1] / 'build/oasis39-chain/i30ddraw.dll'
NEW = {DRIVER: '09d7ad92cb0c2191ca474dd5772d4611c5dfd3bae5de5238b29b2c7fe4b23257',
       NAV: 'ccd0388ca0af2c7a61b0027830f5a5cca4364047514fe2d0e223529764cac216',
       DLL: '6426e5f4be92c1fce20b900cb199ba52236a12acd0b80b80e57c8becbcdfb7c9'}


SERVICE_ROOT = lab.WORK / 'astra41'
SERVICE_DEST = SERVICE_ROOT / 'A008-OFFLINE-PC-ONLY-HOLD'
SERVICE_WORKER = SERVICE_ROOT / 'offline-worker'
SERVICE = NEW | {DRIVER: 'db5c0d9eda37f6c470a5406e228598cab33774ce821c62a42f2cbd21afa7e577'}
BINDING = '18e49d48bc87870e62b876ea4bda4ab9e44c379cb7343938a05b0ceff898000c'


FOLLOW_ROOT = lab.WORK / 'astra42'
FOLLOW_DEST = FOLLOW_ROOT / 'A009-PC-ONLY-HOLD'
FOLLOW = SERVICE | {DRIVER: 'b86f2fb6192cd0a665a10045db74da08578f56d9dd04113292add94f8b82717c'}


def providers(service=False, *, a009=False):
    worker, selected = (SERVICE_WORKER, SERVICE) if service else (WORKER, NEW)
    if a009:
        if not service:
            raise ValueError('A009 requires offline service verification')
        worker, selected = FOLLOW_ROOT / 'candidate-worker', FOLLOW
    if not __debug__:
        raise ValueError('requires assertions')
    records = json.loads((worker / 'abi.json').read_bytes())
    for file in ('i30usb.dll', 'i30nav.dll'):
        r = records[file]
        assert r['device_build'] and r['bounded_exit'] and r['directdraw_output']
        if service and file == 'i30usb.dll':
            assert r['identity_binding'] == BINDING and r['peer_service'] == 'CarService'
        else:
            assert not r.get('identity_binding') and not r.get('peer_service')
        assert not any(r.get(k) for k in ('custom_peer_validation', 'lab_return_probe', 'local_mtls_test',
                                         'aa_diagnostics', 'guidance_trial_virtual_only'))
        assert r['sha256'] == selected['/application/navi/' + file]
    usb = records['i30usb.dll']
    assert usb['ordered_return'] and usb['media_rejoin'] and records['i30nav.dll']['wait_up_on_reset']
    assert usb['video_decoder'] == 'h264bsd' and usb['vid1_policy'] == 'blocked-no-physical-fence'
    if a009:
        assert usb['prompt_start_slots'] == 2 and usb['poc_single_guard']
        assert not any(usb.get(k) for k in ('lab_drain_ms', 'lab_music_head_ms'))
    assert usb['prompt_gap_ms'] == 400
    assert usb['pcm_read_limit'] == 4096 and usb['media_packet_slots'] == usb['playback_slots'] == 4
    assert usb['prompt_packet_ms'] == [20, 40, 80] and usb['usb_guidance']
    result = {k: (DD if k == DLL else worker / Path(k).name).read_bytes() for k in selected}
    assert {k: sha256(v).hexdigest() for k, v in result.items()} == selected
    if service:
        driver = result[DRIVER]
        for label in ('i30-aare-ca.der', 'i30-aare-ca.pem', 'i30-aare-peer-sha256.txt', 'expected phone leaf SHA-256', 'OASIS16 video SETUP'):
            assert label.encode('utf-16le') not in driver
        assert b'CarService' in driver and 'phone service identity or usage rejected'.encode('utf-16le') in driver
    return result


def main(service=False, *, a009=False):
    dest, selected = (SERVICE_DEST, SERVICE) if service else (DEST, NEW)
    if a009:
        dest, selected = FOLLOW_DEST, FOLLOW
    changes = providers(service, a009=a009)
    if dest.exists() or dest.resolve() != dest:
        raise ValueError('fresh local output required')
    assert lab.file_hash(UTC_ROOT / 'manifest.json') == UTC_MANIFEST
    stock, prior = load(OEM / 'GD13MY'), load(UTC_ROOT / 'USB/GD13MY')
    for pair, pins in ((stock, OFFICIAL), (prior, UTC_PINS)):
        assert tuple(sha256(data).hexdigest() for data in pair) == pins
    original, files = dict(app_files(*stock)), dict(app_files(*prior))
    before = hashes(prior)
    assert len(original) == 119 and len(files) == len(before) == 122 and TARGET not in before
    assert before[DRIVER] == PIN and before[NAV] == REAR[NAV] and before[DLL] == PROVIDER
    for key, data in changes.items():
        name, = (k for k in files if k.casefold() == key)
        assert name not in original
        files[name] = data
    patches = {k: v for k, v in files.items() if k in original and v != original[k]}
    extra = {k: v for k, v in files.items() if k not in original}
    assert len(patches) == 10 and len(extra) == 4
    full = assemble(*stock, original, patches, extra)
    expected = before | selected | {TARGET: hashes(stock)[TARGET]}
    assert hashes(full) == expected
    result = _without_rb(full, expected.copy())
    assert hashes(result) == before | selected
    if service:
        old = json.loads((DEST/'installed.json').read_bytes())
        assert expected == old | {DRIVER: selected[DRIVER]} and old[DRIVER] == NEW[DRIVER]
    if a009:
        assert expected == json.loads((SERVICE_DEST/'installed.json').read_bytes()) | {DRIVER: selected[DRIVER]}
    suffix = 'A009' if a009 else ('A008-OFFLINE' if service else 'A008')
    package(dest, 'GD13MY.KOR.SOP.00.061.' + suffix,
            result, expected, UTC_PINS, selected)


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--service'], ['--a009']):
        raise ValueError('unexpected profile')
    main(bool(sys.argv[1:]), a009='--a009' in sys.argv)
