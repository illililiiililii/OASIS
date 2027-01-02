"""Offline comparison of deployable ARM receivers. Never import a private identity."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from check188_worker import ROOT, ce, emu
from check_a011_r14 import DRIVER, PIN, OWNER, INPUT13, R13, R14, PROFILES, checksum
from check_a011_readback import record, folder, read, app_files, hashes, OEM, OFFICIAL, digest
from check_a011_usb_return import Listener
from oasis90_fast import NAVI95, driver90
from oasis88_package import DYNAMIC


class EmptyUnit(Listener):
    """Only public package inventory, no files from the workstation."""
    def __init__(self, path, members, owner):
        super().__init__(path, 'version')
        self.owner_fixture = self.drain_fixture = owner
        self.events.update({7:'Version', 8:'AuthRequired', 9:'AuthFailed', 10:'Approval', 11:'Media'})
        self.members = members
        self.requests = []

    def CreateFileW(self, name, *args):
        path = self.text(name).replace('\\','/').casefold()
        if not path.startswith('/diska/application/navi/') or path[6:] in self.members:
            raise ValueError('cannot simulate a missing file that is present or outside NAVI')
        self.requests.append(path.rsplit('/',1)[1])
        return super().CreateFileW(name, *args)


def negative(raw, members, expected, *, owned=False):
    fields = (b'Hyundai', b'Android Auto', b'i30 GD13MY USB test', b'1.0')
    if checksum(raw) != expected or raw.count(b''.join(x.ljust(36,b'\0') for x in fields)) != 1:
        raise ValueError('unrecognized receiver')
    with TemporaryDirectory(prefix='r14-empty-') as tmp, \
            patch.object(emu, 'FORMAT', Path(os.environ['GD13MY_HOME_EXPORTS'])):
        path = Path(tmp)/'i30usb.dll'
        path.write_bytes(raw)
        path.with_name('abi.json').write_text(json.dumps({path.name:dict(
            aoa_manufacturer='Hyundai', aoa_model='Android Auto', aoa_version='1.0')}))
        assert digest(path) == expected
        if owned and raw.count(OWNER) != 1:
            raise ValueError('expected the complete accessory owner guard')
        guest = EmptyUnit(path, members, expected == PIN or owned)
        attempts = []
        for case in ('version', 'version-disconnect', 'version'):
            guest.requests.clear()
            row = guest.attempt(case, 0x2d00)
            assert row['claimed'] and row['sent'] == 1 and row['pipes'] == [129,1]
            if case == 'version':
                assert row['events'] == ['Switch','Version','AuthRequired','Ready']
                assert guest.requests == ['i30-aare-client.der','i30-aare-client.pem']
                assert row['closed'] == 2
            else:
                assert row['events'] == ['Switch','Failure'] and not guest.requests
                assert row['closed'] == 1
            attempts.append(dict(case=case, events=row['events'], file_reads=len(guest.requests),
                                 transfers_closed=row['closed'], version_writes=row['sent']))
        assert not guest.owner_handles and not guest.allocations and not any(guest.events_open.values())
        assert not guest.transfers and not guest.pipes
        return dict(driver=expected, size=len(raw), trials=attempts, media=False, tls_started=False)


def match_public(blob, profile):
    return all(blob.count(bytes.fromhex(profile[key])) == 1 for key in ('ca_der','ca','client'))


def compare():
    if not __debug__ or sys.argv[1:]:
        raise ValueError('fixed offline comparison only')
    path = ROOT.parent/'Workspace/astra41/offline.json'
    assert path.resolve(strict=True) == path and path.stat().st_size <= 9216
    ce.device_identity_header(path)
    public = json.loads(path.read_bytes())
    assert public['service'] == 'CarService'
    source, = (p for p in DYNAMIC if p.name == 'i30usb.dll')
    assert digest(source) == DYNAMIC[source] and match_public(source.read_bytes(), public)
    pc = driver90(external=True, why=True, packed=True, prompt=True, carry=True,
                  pressure=True, retry=True, ready=True, navi=True)
    assert match_public(pc, public) and len(pc) == NAVI95[1]
    stock = hashes(read(OEM/'GD13MY', OFFICIAL))
    assert len(stock) == 119
    cases = {'PC52-bt-navi95-no-staging': negative(pc, stock, NAVI95[0])}
    for version, pin in ((R13, INPUT13), (R14, PIN)):
        for profile in PROFILES:
            key = version+'-'+profile
            item = record(profile,version)
            base = folder(profile,version)
            assert base.resolve(strict=True) == base and digest(base/'installed.json') == item['pins'][1]
            pair = read(base/'USB/GD13MY',tuple(item['archive']))
            members = stock | hashes(pair)
            assert len(members) == 125 and members == json.loads((base/'installed.json').read_bytes())
            assert members[DRIVER] == pin and not any('i30-aare-client' in s for s in members)
            data, = [v for k,v in app_files(*pair) if k.casefold() == DRIVER]
            assert match_public(data, public) and (OWNER in data) == (version == R14)
            cases[key] = negative(data, members, pin)
    return dict(version=R14, physical=False, phone=False, release=False, public_binding_equal=True,
                pc52_input=DYNAMIC[source], pc52_identity_staged=False, cases=cases)


if __name__ == '__main__':
    print(json.dumps(compare(), indent=2, allow_nan=False))
