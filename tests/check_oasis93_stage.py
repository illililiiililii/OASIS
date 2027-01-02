"""New local PC-only .061 pair, fixed sources, one-shot creation, independent reread."""
from configparser import ConfigParser
import json
import subprocess
import sys

from check_a011_pair import (HOME, OEM, OFFICIAL, directory, inventory, derive, verify_copy,
                             digest, disk_usage, stage_install, check_ini, ARCHIVE_NAMES)
from check_oasis93_side import (build, read, identify, hashes, OWN, VERSION, TARGET, SIDE,
                                R14, folder, record)
from build_gd13my_bench_metadata import verify_inventory

UP = HOME/'A011-R15-enhanced-PC-HOLD'
BACK = HOME/'A011-R15-restore11-PC-HOLD'
RUN = HOME/'A011-R15-enhanced-cycle1'
PINS = [('bfff6b7b04dea3b126ac95b30218b33cf1679cbcd1fde1f8aa291de917cbe837',
         '9ff0bed632c44dd3046c28630eda378ef79a9c42bfd51c531a9ded6a1d92edbe'),
        ('2b0c805689563fb39ab1fbcbd7a66d930687f7cc6e4c5f926e459777285323d2',
         'cd0ba893cbc284c4e141e4aa45c88bb72fe087c47c136d6c24f5a874b9cf4605')]


def receipt():
    return dict(version=VERSION,profile='enhanced',physical=False,release=False,
                rollback=BACK.name,owned_clusters=39222,
                pins=['fc4d8d5da4233851767909399b66cef7851a41c096b9c24faa927c5e7eee76bc',
                      '3fe8c46c05861ee0ca81a2a36a5e7b4b2b751d5da56505f19752c90856b650be'],
                rollback_pins=['4b034331585768b54755528c3f98181478e89129c352f5d30010cae5acd46be2',
                               '66f98f7f2ea82664df7d78948aab017f5d9923468d28f81c233814217475e259'])


def create(root):
    from check_oasis94_build import UP as UP16, BACK as BACK16, RUN as RUN16
    from check_oasis95_stage import UP as UP17, BACK as BACK17, RUN as RUN17
    if (not __debug__ or root not in (UP,BACK,RUN,UP17,BACK17,RUN17,HOME/'A011-R17-enhanced-cycle2',HOME/'A011-R15-enhanced-cycle2',UP16,BACK16,RUN16,HOME/'A011-R17P-enhanced-cycle1') or HOME.resolve(strict=True)!=HOME
            or root.exists() or root.resolve()!=root or disk_usage(HOME).free<=(16<<30)+(512<<20)):
        raise ValueError('empty fixed private PC destination and free space required')
    root.mkdir()
    assert root.resolve(strict=True)==root and not any(root.iterdir())
    subprocess.run(['compact.exe','/C','/Q',str(root)],check=True,stdout=subprocess.PIPE)
    assert root.stat().st_file_attributes & 2048


def check_tree(root):
    from check_oasis94_stage import UP as UP16, BACK as BACK16, PINS as PINS16
    from check_oasis95_stage import UP as UP17, BACK as BACK17, PINS as PINS17
    if not __debug__ or root not in (UP,BACK,UP16,BACK16,UP17,BACK17) or root.resolve(strict=True)!=root:
        raise ValueError('unknown fixture')
    back = root in (BACK,BACK16,BACK17)
    expected = PINS17 if root in (UP17,BACK17) else PINS16 if root in (UP16,BACK16) else PINS
    files = root/'archive'
    assert files.resolve(strict=True)==files
    rollback='r17side11pc' if root==BACK17 else 'r16side11pc' if root==BACK16 else 'r15side11pc'
    meta = derive(OEM,files,a010_return=rollback if back else None)
    for k,v in meta.items():
        assert (files/k).read_bytes()==v
    verify_inventory(OEM,files,meta)
    ini = ConfigParser(interpolation=None)
    ini.read_string(meta['install.ini'].decode('utf8'))
    if back:
        assert all(ini.getint(c,'install')==int(c=='app') for c in ('bsp','app','acc','map','micom','bluetooth'))
        assert not any(ini.getint(c,'format') for c in ('app','map','acc'))
        assert not any(ini.getint('option',k) for k in ('partitioning','reset mode','new ui'))
        assert ini.getint('del','install')==1 and ini.getint('del','filecount')==7 and len(ini['del'])==9
        assert {ini['del'][f'file{i:02d}'].replace('\\','/').casefold() for i in range(1,8)}=={'/diska'+n for n in OWN}
    else:
        check_ini(files/'install.ini',False)
    info = json.loads((root/'manifest.json').read_bytes())['files']
    assert len(info)==verify_copy(root/'USB',info)==44
    for name in [*meta,*ARCHIVE_NAMES]:
        assert digest(files/name)==digest(root/'USB'/('' if name=='i30_2013.ver' else 'GD13MY')/name)
    pair = read(root/'USB/GD13MY',expected[back])
    assert TARGET not in hashes(pair) and (SIDE in hashes(pair)) != back
    return hashes(pair),[digest(root/(n+'.json')) for n in ('manifest','installed')]


def readback():
    stock = hashes(read(OEM/'GD13MY',OFFICIAL))
    up,pins = check_tree(UP)
    back,undo = check_tree(BACK)
    target = stock|up
    assert len(stock)==119 and len(target)==126 and len(back)==11 and len(up)==18
    assert target==json.loads((UP/'installed.json').read_bytes())
    assert stock==json.loads((BACK/'installed.json').read_bytes())
    assert {k:v for k,v in (target|back).items() if k not in OWN}==stock
    assert set(target)-set(stock)==OWN and set(up)-OWN==set(back)
    item = receipt()
    assert pins==item['pins'] and undo==item['rollback_pins']
    return stock,target,item


def stage():
    assert not any(root.exists() for root in (UP,BACK,RUN))
    install,undo,stock,target,meta = build()
    assert list(map(identify,(install,undo)))==PINS
    source = inventory(OEM)
    refs = directory('full119')/'USB/COMMON'
    for root,pair,expected in [(BACK,undo,stock),(UP,install,target)]:
        create(root)
        files = root/'archive'
        files.mkdir()
        for name,value in zip(ARCHIVE_NAMES,pair,strict=True):
            (files/name).write_bytes(value)
        opts = dict(a010_return='r15side11pc' if root==BACK else None)
        for name,value in derive(OEM,files,**opts).items():
            (files/name).write_bytes(value)
        usb = root/'USB'
        usb.mkdir()
        info = stage_install(usb,OEM,source,files,root,pc_maps88=refs,**opts)
        assert len(info)==verify_copy(usb,info)==44
        for name,value in [('installed',expected),('manifest',{'files':info})]:
            with (root/(name+'.json')).open('xb') as out:
                out.write(json.dumps(value,sort_keys=True,indent=2).encode())
        print('checked',root.name,flush=True)
    before,after,report = readback()
    assert before==stock and after==target
    return meta|report


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--stage-pc-hold']):
        raise ValueError('fixed PC test only')
    print(json.dumps(stage() if sys.argv[1:] else readback()[-1],indent=2))
