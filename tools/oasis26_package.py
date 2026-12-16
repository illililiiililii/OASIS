"""OASIS PC-only APP archive. Never targets a USB device."""
from hashlib import sha256
from pathlib import Path
from shutil import disk_usage
import json

from av10_keep import (WORK, OEM, REF, TARGET, OFFICIAL, PINS, load, hashes,
                       _without_rb, ARCHIVE_NAMES, app_files)
from build_gd13my_app_archive import assemble
from build_gd13my_bench_metadata import derive
from stage_gd13my_media import stage_install, inventory, verify_copy, digest

LAB = WORK/'oasis26'
ROOT = LAB/'PC-ONLY-HOLD'
ABI = 'b4a8761be7f19bdac311643a903c38bab92318c14f935db9db8cdd9ecdeb9d65'


def package():
    if not __debug__ or ROOT.resolve()!=ROOT or disk_usage(LAB).free < 20*1024**3:
        raise ValueError('Unsafe location, assertions or headroom')
    build=LAB/'release-worker'
    assert digest(build/'abi.json') == ABI
    abi=json.loads((build/'abi.json').read_bytes())
    unit=abi['i30usb.dll']
    assert unit['device_build'] and unit['vid1_policy']=='blocked-no-physical-fence'
    assert unit['video_decoder']=='h264bsd'
    assert not any(unit.get(k) for k in ('aa_diagnostics','local_mtls_test','field_accel_detail','video_fast_poll','vid1_stream23'))
    stock=load(OEM/'GD13MY')
    rc=load(REF)
    for pair,pins in ((stock,OFFICIAL),(rc,PINS)):
        assert tuple(sha256(b).hexdigest() for b in pair)==pins
    original=dict(app_files(*stock))
    prior=dict(app_files(*rc))
    assert len(original)==119 and len(prior)==123 and original.keys()<=prior.keys()
    patches={n:b for n,b in prior.items() if n in original and b!=original[n]}
    extra={n:b for n,b in prior.items() if n not in original}
    assert len(patches)==11 and {p.casefold() for p in extra}=={
        '/application/navi/'+x for x in ('i30aa.exe','i30usb.dll','i30nav.dll','i30ddraw.dll')}
    for name in ('i30aa.exe','i30usb.dll','i30nav.dll'):
        data=(build/name).read_bytes()
        assert sha256(data).hexdigest()==abi[name]['sha256'] and abi[name]['device_build']
        assert not any(x.encode('utf-16le') in data for x in ('-i30clock','i30-emu-utc.bin','VID23.PC','i30sf9.dll'))
        key,=[k for k in extra if k.casefold().endswith('/'+name)]
        extra[key]=data
    pair=tuple(assemble(*stock,original,patches,extra))
    expected={k.casefold():sha256(b).hexdigest() for k,b in (original|patches|extra).items()}
    assert hashes(pair)==expected
    result=_without_rb(pair,expected.copy())
    expected[TARGET]=hashes(stock)[TARGET]
    assert (hashes(result)|{TARGET:expected[TARGET]})==expected and TARGET not in hashes(result)
    del pair,stock,rc,original,prior,patches,extra
    ROOT.mkdir()
    archive=ROOT/'archive'
    archive.mkdir()
    for name,blob in zip(ARCHIVE_NAMES,result,strict=True):
        (archive/name).write_bytes(blob)
    for name,blob in derive(OEM,archive).items():
        (archive/name).write_bytes(blob)
    print('APP', [digest(archive/n) for n in ARCHIVE_NAMES],flush=True)
    (ROOT/'installed.json').write_text(json.dumps(expected,indent=2))
    usb=ROOT/'USB'
    usb.mkdir()
    files=stage_install(usb,OEM,inventory(OEM),archive,ROOT)
    assert len(files)==44
    print('Verified',verify_copy(usb,files))
    (ROOT/'manifest.json').write_text(json.dumps({'files':files},indent=2))


if __name__=='__main__':
    package()
