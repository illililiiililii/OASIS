"""A008, software decoding only. Build on D: for offline PC qualification."""
from hashlib import sha256
import json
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


def providers():
    if not __debug__:
        raise ValueError('requires assertions')
    records = json.loads((WORKER / 'abi.json').read_bytes())
    for file in ('i30usb.dll', 'i30nav.dll'):
        r = records[file]
        assert r['device_build'] and r['bounded_exit'] and r['directdraw_output']
        assert not any(r.get(k) for k in ('identity_binding', 'lab_return_probe', 'local_mtls_test',
                                         'aa_diagnostics', 'guidance_trial_virtual_only'))
        assert r['sha256'] == NEW['/application/navi/' + file]
    usb = records['i30usb.dll']
    assert usb['ordered_return'] and usb['media_rejoin'] and records['i30nav.dll']['wait_up_on_reset']
    assert usb['video_decoder'] == 'h264bsd' and usb['vid1_policy'] == 'blocked-no-physical-fence'
    assert usb['prompt_gap_ms'] == 400
    assert usb['pcm_read_limit'] == 4096 and usb['media_packet_slots'] == usb['playback_slots'] == 4
    assert usb['prompt_packet_ms'] == [20, 40, 80] and usb['usb_guidance']
    result = {k: (DD if k == DLL else WORKER / Path(k).name).read_bytes() for k in NEW}
    assert {k: sha256(v).hexdigest() for k, v in result.items()} == NEW
    return result


def main():
    changes = providers()
    if DEST.exists() or ROOT.resolve() != ROOT:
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
    expected = before | NEW | {TARGET: hashes(stock)[TARGET]}
    assert hashes(full) == expected
    result = _without_rb(full, expected.copy())
    assert hashes(result) == before | NEW
    package(DEST, 'GD13MY.KOR.SOP.00.061.A008', result, expected, UTC_PINS, NEW)


if __name__ == '__main__':
    main()
