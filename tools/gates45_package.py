"""Audit pinned media. Emit a three-file PC overlay and a complete virtual inventory only."""
import json
from configparser import ConfigParser
from difflib import unified_diff
from hashlib import sha256
from pathlib import Path
import sys
from build_gd13my_bench_metadata import derive,verify_inventory
from gates44_restore import OEM,functions,META
from oasis40_package import FOLLOW_DEST,load,app_files
from stage_gd13my_media import host_files,inventory,digest

LAB=FOLLOW_DEST.parents[1]/'astra45'
DOC=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration'
PIN='b4163cfd2a6e271e9a96daf65936dce0d5c76100fd024951b6b9e44fa5021dff'
LABELS=['factory','A009','APP-return45']
EXTRA={'/application/navi/'+n for n in ('i30aa.exe','i30ddraw.dll','i30nav.dll','i30usb.dll')}
RB='/application/av/rbmedia_lit.gcf'


def changes(a,b):
    return {k:dict(before=a.get(k),after=b.get(k)) for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)}


def members(source):
    items=list(app_files(*load(source/'GD13MY')))
    out={k.casefold():dict(bytes=len(v),sha256=sha256(v).hexdigest()) for k,v in items}
    assert len(out)==len(items)
    return out


def config(path,deletions):
    ini=ConfigParser(interpolation=None,strict=True)
    ini.read_string(path.read_text('utf-8'))
    expected={'bsp':0,'app':1,'map':0,'micom':0,'acc':0,'bluetooth':0}
    assert all(ini.getint(k,'install')==v for k,v in expected.items())
    assert all(ini.getint(k,'format')==0 for k in ('app','map','acc'))
    assert all(ini.getint('option',k)==0 for k in ('partitioning','reset mode','new ui'))
    assert set(ini.sections())==set(expected)|{'option','string.0x0412'}|({'del'} if deletions else set())
    if deletions:
        assert ini.getint('del','install')==1 and ini.getint('del','filecount')==4
        assert len(ini['del'])==6
        paths=[ini['del'][f'file{i:02d}'].replace('\\','/').lower() for i in range(1,5)]
        assert set(paths)=={'/diska'+k for k in EXTRA}
    return expected


def arm_checks(paths,rollback):
    arm=functions()
    ini=paths[META[0]]
    expected=config(ini,rollback)
    reads,flags=arm.ini_component_flags(ini)
    assert reads==expected and arm.selected_components(flags)==['APP']
    crc=paths[META[1]].read_bytes()
    good=arm.manifest_crc(crc,parent=True)
    damaged=bytearray(crc)
    damaged[-8]^=1
    bad=arm.manifest_crc(bytes(damaged))
    assert good['accepted'] and not bad['accepted']
    ref=next(x.split() for x in crc.decode().splitlines() if x.startswith('install.ini\t'))
    raw=ini.read_bytes()
    assert len(raw)==int(ref[1])
    matched=arm.file_crc_compare(ref[2],arm.stock_crc32(raw))
    mismatch=arm.file_crc_compare(ref[2],arm.stock_crc32(raw+b' '))
    assert (matched,mismatch)==('0x1e5e8','0x1e64c')
    fmt={i:arm.app_format_branch(i,0)['reached'] for i in (1,3,4)}
    assert fmt=={1:'0x143e8',3:'0x14404',4:'0x14404'}
    return dict(reads=reads,crc=good,damaged=bad,ini_match=matched,ini_changed=mismatch,
                format_branch=fmt,moviDISK_emergency=arm.app_storage_case(special_store=True))


def review(label):
    assert label.isalnum()
    out=LAB/label
    out.mkdir()
    factory=host_files(OEM)
    install=host_files(FOLLOW_DEST/'USB')
    assert digest(FOLLOW_DEST/'manifest.json')==PIN
    f=inventory(OEM)
    i=inventory(FOLLOW_DEST/'USB')
    assert i==json.loads((FOLLOW_DEST/'manifest.json').read_bytes())['files']
    assert len(i)==len(f)==44 and set(changes(f,i))==set(META)|{'gd13my/app.hdr','gd13my/app.spd.000'}
    assert digest(factory['install.exe'])=='cfe2ea0e84f2bc4fce518315e7e432a89321e2935bc413b0bcaef6774735272a'
    stock,added=members(OEM),members(FOLLOW_DEST/'USB')
    assert added.keys()-stock.keys()==EXTRA and stock.keys()-added.keys()=={RB}
    applied={**stock,**added}
    assert {k:v['sha256'] for k,v in applied.items()}==json.loads((FOLLOW_DEST/'installed.json').read_bytes())
    assert not any(k.endswith(('.pem','.der','.key','.pfx')) for k in applied)
    overlay=derive(OEM,OEM/'GD13MY',a009_stock_return=True)
    verify_inventory(OEM,OEM/'GD13MY',overlay)
    verify_inventory(OEM,FOLLOW_DEST/'USB/GD13MY',{Path(k).name:install[k].read_bytes() for k in META})
    for name,data in overlay.items():
        dest=out/'overlay'/('GD13MY' if name!='i30_2013.ver' else '')/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
    rollback={**factory,**host_files(out/'overlay')}
    r={**f,**inventory(out/'overlay')}
    assert set(changes(f,r))==set(META)
    state={k:v for k,v in applied.items() if k not in EXTRA}
    state.update(stock)
    assert state==stock
    evidence=dict(factory=f,install=i,rollback=r,stock_app=stock,a009_app=applied,
        A009_archive_diff=changes(stock,added),A009_disk_diff=changes(stock,applied),
        rollback_disk_diff=changes(applied,stock),A009_media_diff=changes(f,i),
        rollback_media_diff=changes(f,r),A009_ARM=arm_checks(install,False),
        rollback_ARM=arm_checks(rollback,True))
    sources=[factory,install,rollback]
    for label,source in zip(LABELS,sources):
        data=source[META[0]].read_bytes()
        (out/(label+'.ini')).write_bytes(data)
        if source is factory:continue
        diff=[]
        for k in META:
            diff.extend(unified_diff(factory[k].read_text('utf-8').splitlines(True),
                                     source[k].read_text('utf-8').splitlines(True),
                                     'factory/'+k,label+'/'+k,n=0))
        (out/(label+'.diff')).write_bytes(''.join(diff).encode('utf-8'))
    (out/'inventory.json').write_text(json.dumps(evidence,indent=2,sort_keys=True)+'\n',newline='\n')
    print(out,sorted(changes(applied,stock)),flush=True)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:raise ValueError('fresh PC output label')
    review(sys.argv[1])
