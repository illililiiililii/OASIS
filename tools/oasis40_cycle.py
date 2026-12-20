"""Local emulator only. Require pinned A008 media before any OEM phase."""
from hashlib import sha256
import json
import sys

import oasis32_audit as audit
from oasis30_cycle import lab, cycle, UTC_ROOT, UTC_PINS
from oasis40_package import ROOT, DEST, NEW, providers, DRIVER, hashes, load, TARGET
from oasis40_package import SERVICE_ROOT, SERVICE_DEST, SERVICE, FOLLOW_ROOT, FOLLOW_DEST, FOLLOW
from av10_keep import OFFICIAL

SERVICE_PINS = ('76438ebd1ae9139e84edf50c73111b41c3808037c60e99029a06da6824cce81f',
                '17b6664be08994462c8bf60aa596597478264e35d76ebca2bd9425988a4edfae')
SERVICE_MANIFEST = 'ba7315e2b4cb0afbb6db645b87e308175aedf5f090c8c3a683219583c73ea033'
SERVICE_JOURNALS = ('cca14a6221453575ad1065927d8d01de23875c79b85be2593510095542183c3a',
                    '504d94abc7826ac723cf2b0771c584ce7e16a4037fe905c009caae62843985f0',
                    'dfa5e4ab0795e946388c524d02d566cd5f099378f64aa98f7fe2985b99da3c8e')

SERVICE_RESTORE = ('0c4a4601bc7c5b6c6886da7f8310402bf37373b322198d70dd5d83c88b784051',
                   '96511f375000a8fe3709b41fb64b1b3ac425cdf3efb7573970d08a62bc4f656a',
                   'b8742ba9b2d15a0583d6e47f412e2114f622cf1a07f0301565285f31fa8d07c6')

PINS = ('4bbe6174d317452db9928a3c387fa3f0fc7dbc91d688d550b6a6b62d97b0825e',
        'd8b88cb9479e00f021109b92113196005222f917c7a6f5b7dc42d2aeb0d4757c')
MANIFEST = '3306710e7dfd9f02b25f6407c7f48ef0f0e5d4cb3c63f5039e146a5d471ed25a'
RUN = ROOT / 'cycle-A008'
JOURNALS = ('3327d6b32bcc351469bffe27cd4f6906463df5fe28547a49f12ae8f15edf09d1',
            'f0ec5769f726db353fe46d6061e0ffacbac34431e64b84cca39d5e66b6cfa86c',
            '9a5a9686b16599e5b20d4feb840b324ec240fbf8ac84c302bb21e5bd9efc77ee')


FOLLOW_PINS = ('0c56ce9ba4aefb89b1ad80144534ac1483aef6d229eb143fac822cabc7492e2d',
               'b455f025a47d0b4a83acb18995bc658395127a3dc17fc90166d4528f2b0735a7')
FOLLOW_MANIFEST = 'b4163cfd2a6e271e9a96daf65936dce0d5c76100fd024951b6b9e44fa5021dff'
FOLLOW_JOURNALS = ('49e6a09b077e77774e0bc8e7f0acd427b4fdc4dcbb4b3e1ec4c2a00b848dbea2',
                   '2e71c92ecf2b50613596ef22e083b91edec317eb35566d954ba90e42f72b5a08',
                   '8057011e802c9a744c74cc03f58a9b716f23895cd1d07c3933b8062371c57667')
FOLLOW_RESTORE = ('1a8d6134d005e2eca1c85516eaba5cabb3007ff79fd3f7be9726660cc0e34963',
                  '1d7c744c64ccf62e36451fc9f17e527778647dd4d052c5d30946df0bf843d52a',
                  '2e7e423933cc5f43624cf1285a6617334415e44729e3a512374550c2bb31ed34')


def selection(service, *, a009=False):
    if a009:
        if not service:
            raise ValueError('A009 requires the offline profile')
        return FOLLOW_DEST, FOLLOW, FOLLOW_MANIFEST, FOLLOW_PINS, FOLLOW_ROOT / 'cycle-A009', FOLLOW_JOURNALS
    if service:
        return SERVICE_DEST, SERVICE, SERVICE_MANIFEST, SERVICE_PINS, SERVICE_ROOT / 'cycle-A008-OFFLINE', SERVICE_JOURNALS
    return DEST, NEW, MANIFEST, PINS, RUN, JOURNALS


def offline_trust(entries, *, a009=False):
    """Recognize only the reviewed offline binary. Never qualify a physical target."""
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
    from gd13my_release_preflight import embedded_bench_clock
    members = {}
    for path, data in entries:
        key = path.casefold()
        if (key in members or 'i30-aare-' in key or key.endswith(('.pem', '.key', '.der', '.p12', '.pfx')) or
                b'PRIVATE KEY-----' in data or b'BEGIN CERTIFICATE' in data):
            raise ValueError('Duplicate path or external credential in candidate')
        members[key] = data
    if any(embedded_bench_clock(members)):
        raise ValueError('Embedded bench clock')
    driver = members[DRIVER]
    if sha256(driver).hexdigest() != (FOLLOW if a009 else SERVICE)[DRIVER]:
        raise ValueError('Unreviewed USB driver')
    # Read the public certificate from the reviewed PE itself, without any
    # dependency on the local build profile or on the phone fixture.
    offset = 0x3313e if a009 else 0x331ee
    der = driver[offset:offset+909]
    fingerprint = sha256(der).hexdigest()
    if fingerprint != '49e52efc13ad2ed09f204c3b10698bd84bb7105f510558aa14b8119a5c4ad17f' or driver.count(der) != 1:
        raise ValueError('Embedded public CA mismatch')
    root = x509.load_der_x509_certificate(der)
    key = root.public_key()
    if (not root.extensions.get_extension_for_class(x509.BasicConstraints).value.ca or
            not isinstance(key, RSAPublicKey) or key.key_size != 2048):
        raise ValueError('Unexpected offline root')
    spki = key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
    client = 'e323cc6dd52d1f2a280360a0e92efa04ab3664dd68fab3dd187f03d663feed6d'
    if driver.count(bytes.fromhex(client)) != 1:
        raise ValueError('Head unit binding mismatch')
    return dict(ca_der_sha256=fingerprint, ca_spki_sha256=sha256(spki).hexdigest(),
                ca_expires=root.not_valid_after_utc.isoformat(), client_der_sha256=client,
                service='CarService', target_identity='unverified', target_utc='unverified',
                physical_installation='HOLD')


def verify(service=False, *, a009=False):
    dest, new, manifest, pins, _, _ = selection(service, a009=a009)
    if not __debug__ or not manifest or len(pins) != 2:
        raise ValueError('requires reviewed A008 manifest and payload hashes')
    providers(service, a009=a009)
    actual, diff = audit.verify_media(dest, manifest)
    previous = load(UTC_ROOT / 'USB/GD13MY')
    current = load(dest / 'USB/GD13MY')
    stock = load(lab.OEM / 'GD13MY')
    for pair, expected in ((previous, UTC_PINS), (current, pins), (stock, OFFICIAL)):
        assert tuple(sha256(d).hexdigest() for d in pair) == expected
    members = hashes(current)
    assert len(members) == 122 and TARGET not in members and members == hashes(previous) | new
    assert json.loads((dest / 'installed.json').read_bytes()) == members | {TARGET: hashes(stock)[TARGET]}
    assert not any('i30-aare-' in name or name.endswith(('.pem', '.der', '.key')) for name in members)
    result = dict(files=len(actual), changed=diff, driver=new[DRIVER], manifest=manifest,
                  app_only=True, format=False, partitioning=False, dsp='blocked-no-physical-fence')
    if service:
        from oasis40_package import app_files
        result['offline_trust'] = offline_trust(app_files(*current), a009=a009)
    return result


def main():
    args = sys.argv[1:]
    a009 = args[:1] == ['--a009']
    service = a009 or args[:1] == ['--service']
    if service:
        args = args[1:]
    dest, _, manifest, pins, run, journals = selection(service, a009=a009)
    if args not in (['--verify'], ['--cycle'], ['--audit']):
        raise ValueError('choose --verify, --cycle or --audit')
    result = dict(package=verify(service, a009=a009))
    if args[0] == '--cycle':
        lab.RUN = run
        cycle(dest, pins, manifest)
    if args[0] != '--verify':
        audit.RUN = run
        stages = {side: audit.scope(side) for side in ('install', 'restore')}
        if args[0] == '--audit':
            assert tuple(stage['journal'] for stage in stages['install'].values()) == journals
            if service:
                assert tuple(stage['journal'] for stage in stages['restore'].values()) == (FOLLOW_RESTORE if a009 else SERVICE_RESTORE)
        for phases in stages.values():
            for stage in phases.values():
                assert not any(n for index, n in stage['sectors'].items() if index not in (0, 2))
        result.update(stages)
        if not a009:
            result.update(folder_delta=audit.folder_delta(stages))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
