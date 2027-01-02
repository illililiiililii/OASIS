"""PC-only .061 protected-storage candidate. No access to owner credentials."""
from hashlib import sha256
import json
import os
from pathlib import Path
from unittest.mock import patch

from cryptography.hazmat.primitives import serialization as ser
from check188_worker import _build, ROOT
from check_r14_registration import OPTIONS
from check_a011_r14 import DRIVER, PIN, OWNER, evidence, app_files, _stream_table, identify
from check_a011_r14_auth_path import match_public
from check_oasis95_stage import UP, BACK, PINS, readback, read, hashes, OWN
from check_oasis93_stage import ARCHIVE_NAMES, OEM, derive, check_ini, verify_inventory
from oasis_a011_device_contract import ROM_PIN, imports, COUNTS, NAVI
from oasis_r14_enrollment import ANCHOR, REFERENCE
from inspect_ce_pe import inspect, rom_exports

OUT = ROOT.parent/'Workspace/astra96/R17P-CE-PC-HOLD'
ROM = Path(os.environ['GD13MY_HOME_EXPORTS'])


def compiled(public, exercise):
    info = _build(public, True, True, True, True, False, exercise, protected_key=True, **OPTIONS)
    assert not info['physical'] and not info['release']
    assert info['composition'] == evidence()[0]
    assert info['imports'] == 55 and len(info['usb_cases']) == 26 and info['controls'] == 10
    return info['session']


def rejection_tests(dll, files, private):
    from check_a011_r14_auth_path import EmptyUnit
    from check89_identity import certificates
    from emulate_ce_usb import TlsUsbClient
    _, _, other=certificates(verify_public=True)
    wrong=ser.load_pem_private_key(other['i30-aare-client-key.pem'],password=None)
    mismatch=wrong.private_bytes(ser.Encoding.DER,ser.PrivateFormat.PKCS8,ser.NoEncryption())

    class Denied(EmptyUnit):
        CreateFileW=TlsUsbClient.CreateFileW
        ReadFile=TlsUsbClient.ReadFile
        def CloseHandle(self,h,*args):
            if h in self.positions:
                return TlsUsbClient.CloseHandle(self,h,*args)
            return super().CloseHandle(h,*args)

        def CryptUnprotectData(self,src,desc,context,reserved,prompt,flags,dest):
            if self.answer is None:
                return 0
            addr=self.allocate(len(self.answer),wipe=True)
            self.cpu.mem_write(addr,self.answer)
            self.put(dest,len(self.answer))
            self.put(dest+4,addr)
            return 1

    slot='i30-aare-client-key.der'
    leaf='i30-aare-client.der'
    rows=[]
    for case,change,answer,calls in (
        ('wrong_enrollment',{leaf:other[leaf]},private,0),
        ('raw_der',{slot:private},private,0),
        ('raw_pem',{'i30-aare-client-key.pem':other['i30-aare-client-key.pem']},private,0),
        ('trailing',{slot:files[slot]+b'x'},private,0),
        ('provider_rejection',{},None,1),
        ('malformed_output',{},b'bad',1),
        ('oversize_output',{},b'0'*4097,1),
        ('wrong_pair',{},mismatch,1)):
        g=Denied(dll,{},True)
        g.files=files|change
        if case=='raw_pem':del g.files[slot]
        g.answer=answer
        g.positions={}
        row=g.attempt('version',0x2d00)
        assert row['events']==['Switch','Version','AuthRequired','Ready'],(case,row['events'])
        assert row['sent']==1 and g.calls['CryptUnprotectData']==calls
        assert not g.positions and not g.allocations and not g.owner_handles
        rows.append(case)
    return rows


def simulation():
    from check89_identity import certificates
    from check_a011_owned_session import Return, emu, fixed_peer, overlap
    frames = tuple(emu.stress_frames(30, 12, motion=True))
    public, ctx, files = certificates(verify_public=True)
    key = ser.load_pem_private_key(files.pop('i30-aare-client-key.pem'), password=None)
    private = key.private_bytes(ser.Encoding.DER, ser.PrivateFormat.PKCS8, ser.NoEncryption())
    token = b'nonsecret-test-provider-token'
    files['i30-aare-client-key.der'] = bytes([4, len(token)]) + token
    calls = []

    def provider(g, source, description, context, reserved, prompt, flags, dest):
        assert not (description or reserved or prompt) and flags == 1
        assert not g.word(dest) and not g.word(dest+4)
        assert g.word(context) == 32
        assert bytes(g.cpu.mem_read(g.word(context+4),32)) == bytes.fromhex(public['client'])
        assert bytes(g.cpu.mem_read(g.word(source+4),g.word(source))) == token
        addr = g.allocate(len(private), wipe=True)
        g.cpu.mem_write(addr, private)
        g.put(dest,len(private))
        g.put(dest+4,addr)
        calls.append(True)
        return 1

    def run(dll):
        assert private not in dll.read_bytes() and match_public(dll.read_bytes(),public)
        refused=rejection_tests(dll,files,private)
        with fixed_peer(frames), patch.object(Return,'CryptUnprotectData',provider,create=True):
            result = overlap(frames,dll,files,ctx)
        assert len(calls) == 4 and result['handles_after'] == 0
        return dict(provider='simulated',identity='ephemeral',sessions=len(calls),
                    refused=refused,released=True, physical=False, samsung=False, release=False)

    return compiled(public, run)


def candidate():
    from oasis40_package import BINDING
    from build_ce_usb import device_identity_header
    from check_oasis93_side import sizes, budget
    from check_oasis95_stage import OFFICIAL
    from shutil import disk_usage
    assert not OUT.exists() and OUT.parent.resolve(strict=True)==OUT.parent
    assert disk_usage(OUT.parent).free > (16<<30)+(256<<20)
    assert sha256(ROM.read_bytes()).hexdigest()==ROM_PIN
    modules=json.loads(ROM.read_bytes())['modules']
    profile=ROOT.parent/'Workspace/astra41/offline.json'
    assert profile.resolve(strict=True)==profile
    assert sha256(device_identity_header(profile).encode('ascii')).hexdigest()==BINDING
    public=json.loads(profile.read_bytes())
    assert public['client']==REFERENCE and public['ca']==ANCHOR and public['service']=='CarService'
    assert sha256(bytes.fromhex(public['ca_der'])).hexdigest()==ANCHOR
    stock, before, prior=readback()
    assert before[DRIVER]==PIN
    up=read(UP/'USB/GD13MY',PINS[0])
    undo=read(BACK/'USB/GD13MY',PINS[1])
    files={k.casefold():v for k,v in app_files(*up)}
    assert match_public(files[DRIVER],public)

    def checked(dll):
        raw=dll.read_bytes()
        assert raw.count(OWNER)==1 and match_public(raw,public)
        assert all((dll.parent/n).read_bytes()==files[NAVI+n] for n in ('i30aa.exe','i30nav.dll'))
        exports=rom_exports(ROM)
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            baseline=Path(tmp)/'i30usb.dll'
            baseline.write_bytes(files[DRIVER])
            names=lambda path: {r['name'] for r in inspect(path,exports)['imports']}
            assert names(dll)==names(baseline)|{'CryptUnprotectData'}
        # BearSSL's PEM parser contains the literal generic object prefix.
        assert raw.count(b'-----BEGIN')==files[DRIVER].count(b'-----BEGIN')
        assert not any(x in raw for x in [b'PRIVATE KEY-----', b'-----BEGIN CERTIFICATE-----',
                                          'loaded leaf SHA-256'.encode('utf-16le')])
        return raw

    raw=compiled(public,checked)
    changed=sha256(raw).hexdigest()
    assert changed!=PIN
    install=_stream_table(up,set(files),{DRIVER:raw})
    target=stock|hashes(install)
    assert target==before|{DRIVER:changed} and len(target)==126
    assert {k:v for k,v in (target|hashes(undo)).items() if k not in OWN}==stock
    actual={k.casefold():v for k,v in app_files(*install)}
    assert actual==files|{DRIVER:raw} and not any('i30-aare-client' in k for k in target)
    counts={n:imports(actual[NAVI+n],modules) for n in COUNTS}
    assert counts==COUNTS|{'i30usb.dll':55}
    base=sizes(read(OEM/'GD13MY',OFFICIAL))
    write=sizes(install)
    live={k:v for k,v in (base|write).items() if k not in OWN}
    capacity=dict(install=budget(base,write),restore=budget(live,sizes(undo)))
    assert min(c['margin'] for c in capacity.values())>0
    OUT.mkdir()
    archive=OUT/'archive'
    archive.mkdir()
    for name,data in zip(ARCHIVE_NAMES,install,strict=True):
        (archive/name).write_bytes(data)
    meta=derive(OEM,archive)
    for name,data in meta.items():
        (archive/name).write_bytes(data)
    verify_inventory(OEM,archive,meta)
    check_ini(archive/'install.ini',False)
    assert read(archive,identify(install))==install
    result=dict(version='A011-R17P',imports=sum(counts.values()),receiver=changed,
                original=PIN,bytes=len(raw),changed=[DRIVER],installed_files=len(target),
                stock_files=len(stock),rollback=prior['rollback_pins'],capacity=capacity,
                usb_cases=26,controls=10,storage='CE DPAPI',device_verified=False,
                enrollment=False,phone=False,release=False,
                files={p.name:sha256(p.read_bytes()).hexdigest() for p in archive.iterdir()})
    (OUT/'receipt.json').write_text(json.dumps(result,indent=2),encoding='ascii')
    return result


if __name__=='__main__':
    import sys
    if not __debug__ or sys.argv[1:] not in (['--isolated'],['--candidate']):
        raise ValueError('isolated PC only')
    print(json.dumps(simulation() if sys.argv[1]=='--isolated' else candidate(),indent=2))
