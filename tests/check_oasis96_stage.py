"""Stage a verified key-free PC overlay over immutable .061 maps. No device paths."""
import json
import shutil
import sys
from check_oasis96_protected import OUT, DRIVER, UP, PINS, app_files, read, hashes, readback
from check_oasis93_stage import HOME, OEM, directory, inventory, stage_install, verify_copy, digest, ARCHIVE_NAMES
from check_a011_r14_auth_path import negative

DEST=HOME/'A011-R17P-enhanced-PC-HOLD'
PINS_P=('dad4ba0d1034ed75df7ef27a6d7a5da525bdda157c095543396490089c34f503',
        '2a40ede43fbe2a1cd49c55a0209440e0ffb63bd92ded2183511fa32436e0c37b')
RECEIVER='a0265b9a72a37673c4840e310132f14eebf20cce98db9215a87ac392c437effc'


def stage(create):
    if not __debug__ or DEST.resolve()!=DEST or OUT.resolve(strict=True)!=OUT:
        raise ValueError('fixed PC output only')
    archive=OUT/'archive'
    assert archive.resolve(strict=True)==archive
    stock,before,prior=readback()
    up=read(archive,PINS_P)
    assert hashes(up)==hashes(read(UP/'USB/GD13MY',PINS[0]))|{DRIVER:RECEIVER}
    target=stock|hashes(up)
    assert len(target)==126 and target==before|{DRIVER:RECEIVER}
    usb=DEST/'USB'
    expected=json.loads((UP/'manifest.json').read_bytes())['files']
    for name in (*ARCHIVE_NAMES,'install.ini','install.crc','i30_2013.ver'):
        path=archive/name
        assert path.resolve(strict=True)==path
        expected[('' if name=='i30_2013.ver' else 'gd13my/')+name.casefold()]=dict(
            bytes=path.stat().st_size,sha256=digest(path))
    if create:
        assert not DEST.exists() and shutil.disk_usage(HOME).free>(16<<30)+(512<<20)
        DEST.mkdir()
        usb.mkdir()
        staged=stage_install(usb,OEM,inventory(OEM),archive,DEST,pc_maps88=directory('full119')/'USB/COMMON')
        assert staged==expected
        for name,content in [('installed',target),('manifest',dict(files=expected))]:
            with (DEST/(name+'.json')).open('x',encoding='ascii') as stream:
                json.dump(content,stream,sort_keys=True,indent=2)
    assert usb.resolve(strict=True)==usb and verify_copy(usb,expected)==44
    assert json.loads((DEST/'installed.json').read_bytes())==target
    assert json.loads((DEST/'manifest.json').read_bytes())==dict(files=expected)
    assert read(usb/'GD13MY',PINS_P)==up
    raw=next(v for k,v in app_files(*up) if k.casefold()==DRIVER)
    # The owner guard is common to both releases. Exercise the actual staged DLL.
    result=negative(raw,target,RECEIVER,owned=True)
    assert not result['tls_started'] and not result['media']
    return dict(files=len(expected),bytes=sum(v['bytes'] for v in expected.values()),
                manifest=digest(DEST/'manifest.json'),missing_registration=result['trials'],
                physical=False,enrolled=False,phone=False,release=False)


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--create']):raise ValueError('private PC only')
    print(json.dumps(stage(bool(sys.argv[1:])),indent=2))
