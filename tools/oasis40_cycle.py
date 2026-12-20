"""Local emulator only. Require pinned A008 media before any OEM phase."""
import json
import sys

import oasis32_audit as audit
from oasis30_cycle import lab, cycle, UTC_ROOT, UTC_PINS
from oasis40_package import ROOT, DEST, NEW, providers, DRIVER, hashes, load, TARGET
from av10_keep import OFFICIAL

PINS = ('4bbe6174d317452db9928a3c387fa3f0fc7dbc91d688d550b6a6b62d97b0825e',
        'd8b88cb9479e00f021109b92113196005222f917c7a6f5b7dc42d2aeb0d4757c')
MANIFEST = '3306710e7dfd9f02b25f6407c7f48ef0f0e5d4cb3c63f5039e146a5d471ed25a'
RUN = ROOT / 'cycle-A008'
JOURNALS = ('3327d6b32bcc351469bffe27cd4f6906463df5fe28547a49f12ae8f15edf09d1',
            'f0ec5769f726db353fe46d6061e0ffacbac34431e64b84cca39d5e66b6cfa86c',
            '9a5a9686b16599e5b20d4feb840b324ec240fbf8ac84c302bb21e5bd9efc77ee')


def verify():
    if not __debug__ or not MANIFEST or len(PINS) != 2:
        raise ValueError('requires reviewed A008 manifest and payload hashes')
    providers()
    actual, diff = audit.verify_media(DEST, MANIFEST)
    previous = load(UTC_ROOT / 'USB/GD13MY')
    current = load(DEST / 'USB/GD13MY')
    stock = load(lab.OEM / 'GD13MY')
    from hashlib import sha256
    for pair, pins in ((previous, UTC_PINS), (current, PINS), (stock, OFFICIAL)):
        assert tuple(sha256(d).hexdigest() for d in pair) == pins
    members = hashes(current)
    assert len(members) == 122 and TARGET not in members and members == hashes(previous) | NEW
    assert json.loads((DEST / 'installed.json').read_bytes()) == members | {TARGET: hashes(stock)[TARGET]}
    assert not any('i30-aare-' in name or name.endswith(('.pem', '.der', '.key')) for name in members)
    return dict(files=len(actual), changed=diff, driver=NEW[DRIVER], manifest=MANIFEST,
                app_only=True, format=False, partitioning=False, dsp='blocked-no-physical-fence')


def main():
    if sys.argv[1:] not in (['--verify'], ['--cycle'], ['--audit']):
        raise ValueError('choose --verify, --cycle or --audit')
    result = dict(package=verify())
    if sys.argv[1] == '--cycle':
        lab.RUN = RUN
        cycle(DEST, PINS, MANIFEST)
    if sys.argv[1] != '--verify':
        audit.RUN = RUN
        stages = {side: audit.scope(side) for side in ('install', 'restore')}
        if sys.argv[1] == '--audit':
            assert tuple(stage['journal'] for stage in stages['install'].values()) == JOURNALS
        for phases in stages.values():
            for stage in phases.values():
                assert not any(n for index, n in stage['sectors'].items() if index not in (0, 2))
        result.update(stages, folder_delta=audit.folder_delta(stages))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
