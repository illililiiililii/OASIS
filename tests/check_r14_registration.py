"""Key-free R14 receiver rebinding. Lab archives only exist in RAM.

The sole persistent output mode requires an externally issued public client
certificate chaining to the fixed root, and never writes a USB directory.
"""
import json
from pathlib import Path
import sys
import ssl
from shutil import disk_usage

from check188_worker import _build
from check_a011_r14 import (R14, PIN, DRIVER, OWNER, evidence, OEM, OFFICIAL, read, checksum,
                            assemble, verify_route, app_files, PREFIX, AAC, DIR, NEW)
from check_a011_r14_rebuild import original, DEST, runtime_contract, ARCHIVE_NAMES
from check_a011_r14_auth_path import match_public
from check_a011_readback import NAV
from oasis_r14_enrollment import approved_profile, ROOT, _verify_chain
from oasis_a011_device_contract import NAVI

WORK = ROOT/'Workspace/astra92'
OPTIONS = dict(handoff=True, r7=True, r8=True, r9=True, swipe=True, retry=True,
               display_retry=True, retry_read=True, wave_open=True, version_return=True,
               version_event=True, switch_event=True, drain_event=True, owned=True)


def integration(public, exercise=None):
    if not __debug__ or WORK.resolve()!=WORK or disk_usage(WORK).free<16<<30:
        raise ValueError('checked local PC only')
    sources, expected_modules = evidence()
    spec, _, old = original()
    assert old[DRIVER]==PIN and expected_modules['i30usb.dll']==PIN
    base = read(DEST/'USB/GD13MY',tuple(spec['archive']))
    deployed = {name.casefold():blob for name,blob in app_files(*base)}
    assert checksum(deployed[DRIVER])==PIN and not match_public(deployed[DRIVER],public)
    original_pair = read(OEM/'GD13MY',OFFICIAL)

    def check(path):
        modules = {name:(path.parent/name).read_bytes() for name in ('i30aa.exe','i30nav.dll','i30usb.dll')}
        new = modules['i30usb.dll']
        changed = checksum(new)
        assert changed!=PIN and len(new)==len(deployed[DRIVER]) and new.count(OWNER)==1
        assert match_public(new,public)
        assert all(blob==deployed[PREFIX+k] for k,blob in modules.items() if k!='i30usb.dll')
        shared = {PREFIX+k:v for k,v in modules.items()}
        shared[AAC] = (DIR/'i30lc50.dll').read_bytes()
        assert checksum(shared[AAC])==NEW
        pair, installed, row = assemble('enhanced',original_pair,shared,R14)
        assert installed==old|{DRIVER:changed}
        assert row['stages']==spec['stages'] and list(row['rollback_pins'])==spec['rollback_pins']
        contents = {name.casefold():blob for name,blob in app_files(*pair)}
        assert contents==deployed|{DRIVER:new}
        verify_route('enhanced',contents[DRIVER],contents[NAV])
        check = runtime_contract(contents,installed)
        assert not check['identity_in_payload'] and check['checked']==178
        assert contents[NAVI+'i30usb.dll']==path.read_bytes()
        stats = dict(archive=list(row['archive']),installed_files=len(installed),changed=[DRIVER],
                     receiver=changed,bytes=len(new),imports=check['checked'],
                     rollback=row['rollback'],release=False,physical=False)
        if exercise is not None:
            stats['arm']=exercise(path,contents[DRIVER])
        return pair, stats

    details = _build(public,True,True,True,True,False,check,**OPTIONS)
    assert details['composition']==sources and len(details['usb_cases'])==26 and details['controls']==10
    pair, result = details['session']
    result.update(usb_cases=len(details['usb_cases']),controls=details['controls'])
    return pair, result


def isolated():
    from check89_identity import certificates
    from check_a011_owned_session import emu, fixed_peer, reference, overlap
    from check_a011_source import checked_r14
    frames=tuple(emu.stress_frames(30,12,motion=True))
    with fixed_peer(frames) as motion:
        assert motion==reference('r13-switch-auth')['session']['motion']
    issued, ctx, files=certificates(verify_public=True)
    try:
        leaf=files['i30-aare-client.der']
        root=bytes.fromhex(issued['ca_der'])
        profile=_verify_chain(leaf,root,issued['client'])
        assert profile==issued and ctx.verify_mode==ssl.CERT_REQUIRED
        def exercise(path,raw):
            checked_r14(raw)
            assert all(v not in raw for v in files.values())
            result=overlap(frames,path,files,ctx)
            prior=result['prior']
            return dict(cases=len(prior['paths']),listener_sequences=prior['listener_sequences'],
                        owner_handles=result['handles_after'],speaker_verified=False,
                        paths=[{k:p[k] for k in ('video','video_ack','released','granted','exact_pcm_bytes')}
                               for p in prior['paths']])
        _,report=integration(profile,exercise)
        return report|dict(version=R14,identity='isolated ephemeral',phone=False,
                           usb_written=False,installed=False,archive_retained=False)
    finally:
        files.clear()


def public_hold(path, expected):
    public=approved_profile(path,expected)
    dest=WORK/('R14-public-'+public['client'][:16]+'-PC-HOLD')
    if dest.exists() or dest.resolve()!=dest:
        raise ValueError('preserve earlier result')
    pair,result=integration(public)
    result.update(version=R14,identity='public certificate only',phone=False,installed=False,
                  usb_written=False,device_provisioned=False)
    dest.mkdir()
    for name,raw in zip(ARCHIVE_NAMES,pair,strict=True):
        with (dest/name).open('xb') as stream:
            assert stream.write(raw)==len(raw)
    assert read(dest,tuple(result['archive']))==pair
    with (dest/'PC-HOLD.json').open('x',encoding='utf8') as stream:
        json.dump(result,stream,indent=2)
    return result


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    if sys.argv[1:]==['--isolated']:
        report=isolated()
    elif len(sys.argv)==4 and sys.argv[1]=='--public-hold':
        report=public_hold(Path(sys.argv[2]),sys.argv[3])
    else:
        raise ValueError('expected --isolated or --public-hold PUBLIC_CHAIN RECEIPT_SHA256')
    print(json.dumps(report,indent=2,allow_nan=False))
