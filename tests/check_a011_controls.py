"""R4 and R6 through R13 menu-installed UI, AAC and media files, closed peer and RAM-only test receiver."""
from hashlib import sha256
import json
import sys

from check_a011_pair import R4,R6,R7,R8,R9,R10,R11,R12,R13,R14,INPUT13,INPUT12,INPUT11,RADIO,RADIO10,INPUT10,DISPLAY10,DISPLAY,DISPLAY7,INPUT7,INPUT8,INPUT9,BT,BT8,PROJECTION_PIN,UI,NEW,PREFIX,AAC,NAV,TARGET
from check_a011_readback import record,folder
from check89_layout import describe,runs
from check89_live import read_sectors,mount,read_files,PREF,config,v
from check194_extent import checked_image
from check89_renderer import FOOTER
from check_a011_cycle import HOME

R15='A011-R15'
# Laboratory-only R12 variant, never a package revision or a new journal.
DRAINED='R12-media-head-ram'
MIX='R12-full-mix-ram'
WAVE='R12-full-mix-wave-ram'
RAM_TRIALS=(DRAINED,MIX,WAVE)
TRIALS={R4:('a011r4-enhanced','2114','2115'),
        R6:('a011r6-enhanced','2134','2135'),
        R7:('a011r7-enhanced','2144','2145'),
        R8:('a011r8-enhanced','2154','2155'),
        R9:('a011r9-enhanced','2164','2165'),
        R10:('a011r10-enhanced','2174','2175'),
        R11:('a011r11-enhanced','2184','2185'),
        R12:('a011r12-enhanced','2194','2195'),
        R13:('a011r13-enhanced','2224','2225'),
        R14:('a011r14-enhanced','2234','2235'),
        R15:('a011r15-enhanced','2244','2245'),
        DRAINED:('a011r12-enhanced','2204','2205'),
        MIX:('a011r12-enhanced','2214','2215'),
        WAVE:('a011r12-enhanced','2216',None)}
PROFILE,NUMBER,TUNER=TRIALS[R4]
PANELS={n:v for v,(_,n,_) in TRIALS.items()}
TUNERS={n:v for v,(_,_,n) in TRIALS.items() if n is not None}
# Keep 2155 as the rejected clock observation. Never overwrite its evidence.
IDLE_R8='2156'
assert IDLE_R8 not in TUNERS and IDLE_R8 not in PANELS
TUNERS[IDLE_R8]=R8
# Never replace 2224 or use it as a successful comparison.
IDLE_R13='2226'
assert IDLE_R13 not in PANELS and IDLE_R13 not in TUNERS
PANELS[IDLE_R13]=R13
REAR_R13='2227'
assert REAR_R13 not in PANELS and REAR_R13 not in TUNERS
PANELS[REAR_R13]=R13
PAINT_R13='2228'
assert PAINT_R13 not in PANELS and PAINT_R13 not in TUNERS
PANELS[PAINT_R13]=R13
ATTACH_R13='2229'
assert ATTACH_R13 not in PANELS and ATTACH_R13 not in TUNERS
PANELS[ATTACH_R13]=R13
LAYERS_R13='2230'
assert LAYERS_R13 not in PANELS and LAYERS_R13 not in TUNERS
PANELS[LAYERS_R13]=R13
WARNING_R14='2231'
assert WARNING_R14 not in PANELS and WARNING_R14 not in TUNERS
PANELS[WARNING_R14]=R13
DISPATCH_R14='2232'
assert DISPATCH_R14 not in PANELS and DISPATCH_R14 not in TUNERS
PANELS[DISPATCH_R14]=R13
REAR_R14='2233'
assert REAR_R14 not in PANELS and REAR_R14 not in TUNERS
PANELS[REAR_R14]=R14
REAR_R15='2243'
assert REAR_R15 not in PANELS and REAR_R15 not in TUNERS
PANELS[REAR_R15]=R15
TUNER_TIMEOUT_R14='2236'
TUNER_CLOCK_R14='2237'
TUNER_CAPTURE_R14='2238'
assert TUNER_CAPTURE_R14 not in TUNERS and TUNER_CAPTURE_R14 not in PANELS
TUNERS[TUNER_CAPTURE_R14]=R14


def rejected_clock(root):
    original=root/'mtls89renderFooter174x2224'
    path=original/'clock89.json'
    if (not __debug__ or path.resolve(strict=True)!=path or (original/'closed89.json').exists()):
        raise ValueError('original failed clock receipt required')
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!='376f488330e0db3fedf78634e57cb9aaf14d33da9ed7ec3b2badacd4d7cbda05':
        raise ValueError('changed 2224 clock')
    clock=json.loads(raw)
    assert clock['terminal_time_error'] and not clock['discovery']
    assert clock['elapsed_utc_ms']==[[1353,4000]]
    return IDLE_R13

DRIVER=PREFIX+'i30usb.dll'


def options(args,*,tuner=False):
    choices={():R4,('--r6',):R6,('--r7',):R7,('--r8',):R8,('--r9',):R9,('--r10',):R10,('--r11',):R11,('--r12',):R12,('--r13',):R13,('--r14',):R14,('--r15',):R15,('--media-head',):DRAINED,('--full-mix',):MIX}
    if not tuner:choices[('--mix-wave',)]=WAVE
    audit=args[:1]==['--audit']
    key=tuple(args[1:] if audit else args)
    if not __debug__ or key not in choices:
        raise ValueError('only fixed menu trials')
    return choices[key],audit


def receipts(version=R4):
    from check_a011_source import r4_source,ROOT,UNIT
    if not __debug__ or version not in TRIALS:
        raise ValueError('reviewed enhanced menu build required')
    if version in RAM_TRIALS:
        return receipts(R12)|{'ram_trial':version}
    if version==R4:
        r4_source()
    else:
        src=ROOT/UNIT
        assert src.resolve(strict=True)==src
        assert sha256(src.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==PROJECTION_PIN[R14 if version==R15 else version]
    directory=HOME/(version+'-enhanced-cycle1')
    path=directory/'install-cold.json'
    if not path.is_file() or path.resolve()!=path:
        raise ValueError(f'verified {version} enhanced cold boot required')
    receipt=json.loads(path.read_bytes())
    if version==R15:
        from check_oasis93_stage import receipt as expected
        info=expected()
        assert receipt['install-cold']['media']['runs']==[[14812,152767]]
    else:
        info=record('enhanced',version)
    assert receipt['version']==version and receipt['profile']=='enhanced' and receipt['physical'] is False
    assert receipt['pins']==info['pins'] and receipt['rollback_pins']==info['rollback_pins']
    assert receipt['install-cold']['cold_menu'] and not receipt['install-cold']['overlay_sectors'][0]
    return receipt


def guard(app,js,receipt):
    version=receipt['version']
    assert version in TRIALS
    assert len(js)==4 and js[0][1]==receipt['seed']['pin']
    for (path,pin),step in zip(js[1:],('install-prepared','install-applied','install-cold'),strict=True):
        assert path==HOME/(version+'-enhanced-cycle1')/step/'writes.bin' and pin==receipt[step]['pin']
    if version==R15:
        from check_oasis93_stage import UP
        src=UP/'installed.json'
    else:
        src=folder('enhanced',version)/'installed.json'
    assert src.resolve()==src and sha256(src.read_bytes()).hexdigest()==receipt['pins'][1]
    assert len(app)==(126 if version==R15 else 125) and {k:h.hex() for k,h in app.items()}==json.loads(src.read_bytes())
    assert app[NAV].hex()==UI and app[AAC].hex()==NEW
    if version==R15:
        from check_oasis93_side import RADIO_PIN,SIDE,MEDIA
        from check_a011_r14 import PIN
        assert app[PREFIX+'i30nav.dll'].hex()==DISPLAY10 and app[DRIVER].hex()==PIN
        assert app[RADIO].hex()==RADIO_PIN and app[BT].hex()==BT8 and app[SIDE].hex()==MEDIA
    elif version==R14:
        from check_a011_r14 import PIN
        from check_a011_r14_warning import DISPATCH_PIN
        assert app[PREFIX+'i30nav.dll'].hex()==DISPLAY10 and app[DRIVER].hex()==PIN
        assert app[RADIO].hex()==DISPATCH_PIN and app[BT].hex()==BT8
    elif version in (R10,R11,R12,R13):
        assert app[PREFIX+'i30nav.dll'].hex()==DISPLAY10 and app[DRIVER].hex()=={R10:INPUT10,R11:INPUT11,R12:INPUT12,R13:INPUT13}[version]
        assert app[RADIO].hex()==RADIO10 and app[BT].hex()==BT8
    elif version in (R6,R7,R8,R9):
        assert app[PREFIX+'i30nav.dll'].hex()==(DISPLAY7 if version in (R7,R8,R9) else DISPLAY)
    if version in (R8,R9):
        assert app[DRIVER].hex()==(INPUT9 if version==R9 else INPUT8) and app[BT].hex()==BT8
    elif version==R7:
        assert app[DRIVER].hex()==INPUT7


def driver_clusters(version):
    return {R4:493,R6:493,R7:494,R8:495,R9:495,R10:497,R11:497,R12:497,R13:498,R14:498,R15:498}[version]


def overlay(image,js,app,files,dll,*,version=R4,attach=False,warning=False):
    if warning not in (False,True,DISPATCH_R14):raise ValueError('unknown warning trial')
    dispatch=warning==DISPATCH_R14
    if warning and (version!=R13 or attach):raise ValueError('isolated warning only')
    if attach and version!=R13:raise ValueError('R13 attach only')
    if not __debug__ or not isinstance(image,v.AppPartitionOverlay):
        raise ValueError('volatile laboratory overlay required')
    receipt=receipts(version)
    guard(app,js,receipt)
    extended=version in RAM_TRIALS
    if extended:
        from check_a011_source import checked_drained,checked_mix
        from check_a011_head_ram import ownership,extension
        {DRAINED:checked_drained,MIX:checked_mix,WAVE:checked_mix}[version](dll)
    elif attach:
        from check_a011_source import checked_attach
        checked_attach(dll)
    elif version in (R14,R15):
        from check_a011_source import checked_r14
        checked_r14(dll)
    elif version==R13:
        from check_a011_source import checked_r13
        checked_r13(dll)
    elif version in (R10,R11,R12):
        checked_image(dll,254464,209920,r12=version==R12)
    elif version in (R8,R9):
        checked_image(dll,253440,208896)
    elif version==R7:
        checked_image(dll,252928,208384)
    else:
        checked_image(dll,252416,207872)
    assert set(files)=={'i30-aare-client.der','i30-aare-client-key.pem'}
    parts,sectors=read_sectors(image,js)
    def digest(data):
        return sha256(data).digest()
    def placement(fs,extra=0):
        item=fs._get_dir_entry(driver)
        chain=list(fs.fs.get_cluster_chain(item.get_cluster()))
        count=driver_clusters(receipt['version'])+extra
        assert item.filesize==count*512 and len(chain)==len(set(chain))==count
        media=describe(fs)[0]
        assert [list(pair) for pair in runs(media)]==receipt['install-cold']['media']['runs']
        return chain,media
    assert digest(config(image,parts,sectors)).hex()==PREF
    with mount(image,parts,sectors,0) as fs:
        assert read_files(fs)==app and app[DRIVER]!=digest(dll)
        paths={name.casefold():name for name in fs.walk.files('/')}
        driver=paths[DRIVER]
        prefix=driver.rsplit('/',1)[0]+'/'
        assert prefix.casefold()==PREFIX
        before=placement(fs)
        if warning:
            from check_a011_r14_warning import build,PIN,DISPATCH_PIN
            from check_a011_aa_warning import evidence
            if dispatch:PIN=DISPATCH_PIN
            evidence(dispatch=dispatch)
            av=paths[RADIO]
            assert app[RADIO].hex()==RADIO10
            def av_chain(volume):
                entry=volume._get_dir_entry(av)
                assert entry.filesize==635904
                return list(volume.fs.get_cluster_chain(entry.get_cluster()))
            chain=av_chain(fs)
            trial=build(dispatch=dispatch)
            assert len(chain)==len(set(chain))==len(trial)//512
        if extended:original=ownership(image,parts,sectors,fs)
        panel=fs.readbytes(paths[NAV])
        template=FOOTER[0].read_bytes()
        assert digest(template).hex()==FOOTER[1] and len(panel)==6205952
        assert template.startswith(panel) and not any(template[len(panel):])
    with mount(image,parts,sectors,0,True) as fs:
        if warning:
            with fs.openbin(av,'r+') as fp:
                assert fp.write(trial)==len(trial)
        with fs.openbin(driver,'r+') as stream:
            assert stream.write(dll)==len(dll)
        for name,data in files.items():
            assert not fs.exists(prefix+name)
            fs.writebytes(prefix+name,data)
    with mount(image,parts,sectors,0) as fs:
        expected=app|{DRIVER:digest(dll)}|{PREFIX+k:digest(v) for k,v in files.items()}
        if warning:
            expected[RADIO]=bytes.fromhex(PIN)
            assert av_chain(fs)==chain
        assert read_files(fs)==expected
        after=placement(fs,int(extended))
        if extended:
            assert after[0][:-1]==before[0] and after[1]==before[1]
            extension(original,ownership(image,parts,sectors,fs),files)
        else:
            assert after==before
    with mount(image,parts,sectors,2,True) as fs:
        assert not fs.exists('/i30-aa-neon-bgra.opt') and not fs.exists('/i30-aa-accel.opt')
        marker='/i30-aa-usb-audio.opt'
        if not fs.exists(marker):fs.writebytes(marker,b'')
        assert fs.isfile(marker) and fs.readbytes(marker)==b''
    assert digest(config(image,parts,sectors)).hex()==PREF
    image.seek(0)
    layout=summary(receipt)
    assert layout['driver_clusters']==len(after[0]) and layout['media_extents']==len(runs(before[1]))
    assert layout['media']==app[TARGET].hex()
    if attach:layout=dict(layout,ram_trial='attach-2229')
    if warning:layout=dict(layout,ram_trial='warning-2232' if dispatch else 'warning-2231',av_trial=PIN)
    return sectors,layout


def summary(receipt):
    version=receipt['version']
    assert version in TRIALS
    if 'ram_trial' in receipt:
        if version!=R12 or receipt['ram_trial'] not in RAM_TRIALS:raise ValueError('R12 RAM only')
        original=receipt.copy()
        del original['ram_trial']
        return summary(original)|dict(ram_trial=receipt['ram_trial'],driver_clusters=498,installed_driver_clusters=497)
    if version==R15:
        from check_oasis93_stage import UP,digest
        src=UP/'installed.json'
        assert src.resolve(strict=True)==src and digest(src)==receipt['pins'][1]
        media=json.loads(src.read_bytes())[TARGET]
    else:
        media=record('enhanced',version)['files'][TARGET]
    extra={}
    if version==R15:
        from check_oasis93_side import MEDIA,SIDE
        assert json.loads(src.read_bytes())[SIDE]==MEDIA
        extra['av_side']=MEDIA
    return dict(trial=FOOTER[1],physical=False,version=version,profile='enhanced',
                cold=receipt['install-cold']['pin'],receiver='temporary laboratory',unchanged=125 if version==R15 else 124,
                driver_clusters=driver_clusters(version),media_extents=receipt['install-cold']['media']['extents'],
                media=media,aac=NEW,ui=UI,**extra)


def audit_menu(version=R4):
    from check194_route import evidence
    return evidence(TRIALS[version][1],menu_a011=True)


if __name__=='__main__':
    version,auditing=options(sys.argv[1:])
    if not auditing:
        from check111_controls import Controls,TAGS,ROOT,main
        tag=TAGS[64]+TRIALS[version][1]
        if (ROOT/tag).exists():raise ValueError('preserve prior test')
        receipts(version)
        main(tag,'retire','stages',guest=Controls,home=True,renderer=64,
             route170=True,worker194=True,menu_a011=True)
    print(json.dumps(audit_menu(version),indent=2,allow_nan=False))
