"""R4 menu-installed UI, AAC and media files, closed peer and RAM-only test receiver."""
from hashlib import sha256
import json
import sys

from check_a011_pair import R4,UI,NEW,PREFIX,AAC,NAV,TARGET,PROJECTION_PIN
from check_a011_readback import record,folder
from check89_layout import describe,runs
from check89_live import read_sectors,mount,read_files,PREF,config,v
from check194_extent import checked_image
from check188_worker import ROOT
from check89_renderer import FOOTER
from check_a011_cycle import HOME

PROFILE='a011r4-enhanced'
NUMBER='2114'
TUNER='2115'
DRIVER=PREFIX+'i30usb.dll'


def receipts():
    source=ROOT/'src/ce/ce_aa_projection.c'
    if not __debug__ or sha256(source.read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=PROJECTION_PIN[R4]:
        raise ValueError('pinned R4 projection required')
    directory=HOME/(R4+'-enhanced-cycle1')
    path=directory/'install-cold.json'
    if not path.is_file() or path.resolve()!=path:
        raise ValueError('verified R4 enhanced cold boot required')
    receipt=json.loads(path.read_bytes())
    info=record('enhanced',R4)
    assert receipt['version']==R4 and receipt['profile']=='enhanced' and receipt['physical'] is False
    assert receipt['pins']==info['pins'] and receipt['rollback_pins']==info['rollback_pins']
    assert receipt['install-cold']['cold_menu'] and not receipt['install-cold']['overlay_sectors'][0]
    return receipt


def guard(app,js,receipt):
    assert len(js)==4 and js[0][1]==receipt['seed']['pin']
    for (path,pin),step in zip(js[1:],('install-prepared','install-applied','install-cold'),strict=True):
        assert path==HOME/(R4+'-enhanced-cycle1')/step/'writes.bin' and pin==receipt[step]['pin']
    src=folder('enhanced',R4)/'installed.json'
    assert src.resolve()==src and sha256(src.read_bytes()).hexdigest()==receipt['pins'][1]
    assert len(app)==125 and {k:h.hex() for k,h in app.items()}==json.loads(src.read_bytes())
    assert app[NAV].hex()==UI and app[AAC].hex()==NEW


def overlay(image,js,app,files,dll):
    if not __debug__ or not isinstance(image,v.AppPartitionOverlay):
        raise ValueError('volatile laboratory overlay required')
    receipt=receipts()
    guard(app,js,receipt)
    checked_image(dll,252416,207872)
    assert set(files)=={'i30-aare-client.der','i30-aare-client-key.pem'}
    parts,sectors=read_sectors(image,js)
    def digest(data):
        return sha256(data).digest()
    def placement(fs):
        item=fs._get_dir_entry(driver)
        chain=list(fs.fs.get_cluster_chain(item.get_cluster()))
        assert item.filesize==len(dll) and len(chain)==len(set(chain))==493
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
        panel=fs.readbytes(paths[NAV])
        template=FOOTER[0].read_bytes()
        assert digest(template).hex()==FOOTER[1] and len(panel)==6205952
        assert template.startswith(panel) and not any(template[len(panel):])
    with mount(image,parts,sectors,0,True) as fs:
        with fs.openbin(driver,'r+') as stream:
            assert stream.write(dll)==len(dll)
        for name,data in files.items():
            assert not fs.exists(prefix+name)
            fs.writebytes(prefix+name,data)
    with mount(image,parts,sectors,0) as fs:
        expected=app|{DRIVER:digest(dll)}|{PREFIX+k:digest(v) for k,v in files.items()}
        assert read_files(fs)==expected and placement(fs)==before
    with mount(image,parts,sectors,2,True) as fs:
        assert not fs.exists('/i30-aa-neon-bgra.opt') and not fs.exists('/i30-aa-accel.opt')
        marker='/i30-aa-usb-audio.opt'
        if not fs.exists(marker):fs.writebytes(marker,b'')
        assert fs.isfile(marker) and fs.readbytes(marker)==b''
    assert digest(config(image,parts,sectors)).hex()==PREF
    image.seek(0)
    layout=summary(receipt)
    assert layout['driver_clusters']==len(before[0]) and layout['media_extents']==len(runs(before[1]))
    assert layout['media']==app[TARGET].hex()
    return sectors,layout


def summary(receipt):
    return dict(trial=FOOTER[1],physical=False,version=R4,profile='enhanced',
                cold=receipt['install-cold']['pin'],receiver='temporary laboratory',unchanged=124,
                driver_clusters=493,media_extents=receipt['install-cold']['media']['extents'],
                media=record('enhanced',R4)['files'][TARGET],aac=NEW,ui=UI)


def audit_menu():
    from check194_route import evidence
    return evidence(NUMBER,menu_a011=True)


if __name__=='__main__':
    if __debug__ and sys.argv[1:]==['--audit']:
        print(json.dumps(audit_menu(),indent=2,allow_nan=False))
        sys.exit(0)
    if not __debug__ or sys.argv[1:]:
        raise ValueError('fixed R4 settings profile only')
    from check111_controls import Controls,TAGS,main
    receipts()
    main(TAGS[64]+NUMBER,'retire','stages',guest=Controls,home=True,renderer=64,
         route170=True,worker194=True,menu_a011=True)
    print(json.dumps(audit_menu(),indent=2,allow_nan=False))
