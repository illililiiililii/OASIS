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
VERSION='A011-R17P'
RUN=HOME/(VERSION+'-enhanced-cycle1')


def receipt():
    from check_oasis95_stage import receipt as previous
    return previous()|dict(version=VERSION,pins=[
        'd503cd5ef1c4c622d52ad4ca870d7bbb0130025dedc24f2a89039cb04e0b3803',
        '98b5abfdab37b6b96cc6db4321b378378a2570427c7c4c3f2d26204c1f0efcc0'])


def checked_pair():
    item=receipt()
    assert [digest(DEST/(s+'.json')) for s in ('manifest','installed')]==item['pins']
    assert stage(False)['manifest']==item['pins'][0]
    stock,old,_=readback()
    target=json.loads((DEST/'installed.json').read_bytes())
    assert target==old|{DRIVER:RECEIVER}
    return stock,target,item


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


def checked_app():
    """Open only the closed, journaled R17P install. No workstation enrollment."""
    from check_a011_cycle import SEED,ORDER,observe,replay_steps,selection,commands
    from check_oasis95_stage import PANEL,NAV
    cold_receipt=RUN/'install-cold.json'
    if not __debug__ or cold_receipt.resolve(strict=True)!=cold_receipt:
        raise ValueError('a verified R17P cold boot is required')
    pin=digest(cold_receipt)
    if pin!='e5cc7d81a549c7b9210c4496fd7a48b21da53c27f69c24b86a932cecf7bc56b9':
        raise ValueError('unexpected R17P cold receipt')
    stock,target,item=checked_pair()
    js=[SEED]
    stock,app=({k:bytes.fromhex(v) for k,v in files.items()} for files in (stock,target))
    prior,seed=observe(js,stock)
    assert seed['marker'] is None and seed['settings']==18
    assert json.loads((RUN/'consent.json').read_bytes())==commands(*selection(True)[1])
    report=dict(version=VERSION,profile='enhanced',physical=False,seed=seed,
                pins=item['pins'],rollback_pins=item['rollback_pins'])
    replay_steps(RUN,ORDER[:3],js,report,stock,app,prior)
    cold=report['install-cold']
    assert len(js)==4 and len(app)==126 and cold['app_count']==126 and cold['cold_menu']
    assert cold['raw']==report['install-applied']['raw'] and cold['marker'] is None
    assert cold['media']['runs']==[[14812,152767]] and cold['overlay_sectors'][:2]==[0,0]
    assert app[DRIVER]==bytes.fromhex(RECEIVER) and app[NAV]==bytes.fromhex(PANEL)
    assert not any('i30-aare-' in name.casefold() for name in app)
    assert digest(cold_receipt)==pin and all(digest(path)==h for path,h in js)
    return js,app


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--create']):raise ValueError('private PC only')
    print(json.dumps(stage(bool(sys.argv[1:])),indent=2))
