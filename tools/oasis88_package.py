"""Pinned .061 OEM virtual install pairs. No device, drive-letter or output argument."""
import json
import sys
from hashlib import sha256
from pathlib import Path
from configparser import ConfigParser
from shutil import disk_usage
from oasis40_cycle import FOLLOW_DEST, FOLLOW_PINS, FOLLOW_MANIFEST, lab
from av10_keep import OEM, OFFICIAL, TARGET, ARCHIVE_NAMES, _without_rb, load, hashes, app_files
from build_gd13my_app_archive import assemble
from build_gd13my_bench_metadata import derive
from stage_gd13my_media import stage_install, inventory, verify_copy, digest

HOME = lab.WORK/'astra88'
DOC = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration'
SW = HOME/'sw3/stream23/isolated-field-diagnostic-batch'
DYNAMIC = {
    SW/'i30usb.dll': 'a1d26bfa8097f483297bb7df3d3369dbb28b486c70fa9bbd082bf8b4cfde199d',
    SW/'i30nav.dll': '771c9d6724dcf84c20b1ef59f967edbe54ddcd560192a368bffe78314f639d04',
    lab.WORK/'accel9-ce/probe3/i30sf9.dll': '7195abcaf2ba82e7b1680b2d8632a4a02cdf8b1d67ad112231633bc3ae2fade0',
    lab.WORK/'astra84/sat84/i30lc50.dll': '05aeb401263fac2bb639cd1502ceccf2bcc1b2fc199de7b12d9c18396f0365c9',
}
OWNED = {'/application/navi/'+n for n in ('i30aa.exe','i30usb.dll','i30ddraw.dll','i30nav.dll','i30sf9.dll','i30lc50.dll')}
PROFILES = ('base','enhanced','retain118','full119')


PARTNERS={'base':'retain118','enhanced':'full119'}
PINS={
'base':('66eaefb7c74948b2331887770d252b526c6721d41f9b5105d9a3ef1193b16926','16449b2a1f600b7891b77392cfd4d24e1804c44a9e363288db82620873cb9cc3'),
'enhanced':('fed243dd78dc22697abcffba329032f91d8353f8e269ee4a03d0ea719d7be715','fb1601e33ff0f673cd557177543a935b4120188c4b7d2eb2ff30c8fedf5ebe66'),
'retain118':('df7085dc75cfe567cc1575aa74fcaa21e67adb3bb794bc49d62aa1fd63b77870','66f98f7f2ea82664df7d78948aab017f5d9923468d28f81c233814217475e259'),
'full119':('078aa3d368e44c0c96f6de3d38400e7da42160efc45f72cfb136b4a577671390','66f98f7f2ea82664df7d78948aab017f5d9923468d28f81c233814217475e259'),
}


def directory(profile):
    if profile not in PROFILES or not __debug__ or HOME.resolve()!=HOME:
        raise ValueError('only a named PC profile under astra88')
    return HOME/('A010-'+profile+('-paired' if profile=='base' else '-compact' if profile=='enhanced' else '')+'-PC-HOLD')


def read(path, pins):
    pair=load(path)
    assert tuple(sha256(x).hexdigest() for x in pair)==pins
    return pair


def overlay(files):
    from oasis47_phone import home_images
    import oasis58_av, oasis62_av, oasis63_ui
    before={n.casefold():b for n,b in files.items()}
    pc=json.loads((DOC/'oasis87/ui-diff.json').read_bytes())['PC44']
    apps,_=home_images('claim56','--home63',True,True,map65=44)
    changes={p.casefold():b for p,b in apps.items()}
    nav=oasis63_ui.NAV.casefold()
    changes[nav]=bytes(oasis63_ui.other_scene(before[nav])[0])
    art=oasis58_av.art()
    assert len(list(oasis58_av.ranges(before[TARGET],art)))==646
    changes[TARGET]=bytes(oasis62_av.render(art)[0])
    assert changes.keys()==pc.keys()
    for key,b in changes.items():
        assert sha256(before[key]).hexdigest()==pc[key]['before']
        assert sha256(b).hexdigest()==pc[key]['after']
    return changes


def identical_records(data):
    """Share whole, equal RC records only. Check every indexed lookup again."""
    from struct import pack_into, unpack_from
    from retheme_gd13my_gcf import index_layout
    from oasis27_delta import resources
    index,count,head,shots=index_layout(data)
    first,records=resources(data)
    assert first==head and count==len(records)
    out=bytearray(data[:head])
    positions={}
    for i,(_,raw) in enumerate(records):
        assert raw[:3]==b'RC\x01' and len(raw)==7+unpack_from('<I',raw,3)[0]
        if raw not in positions:
            positions[raw]=len(out)-head
            out.extend(raw)
        pack_into('<I',out,index+20*i+16,positions[raw])
    result=bytes(out)
    assert index_layout(result)==(index,count,head,shots)
    for i,(_,raw) in enumerate(records):
        pos=index+20*i
        assert result[pos:pos+16]==data[pos:pos+16]
        off=head+unpack_from('<I',result,pos+16)[0]
        assert result[off:off+len(raw)]==raw
    print('GCF',count,'unique',len(positions),'saved',len(data)-len(result))
    return result


def payload(profile,stock,old,*,rear89=False,rear91=False):
    if rear91 and (rear89 or profile!='enhanced' or not __debug__):
        raise ValueError('exclusive enhanced in-memory comparison only')
    if rear89 and profile!='enhanced':
        raise ValueError('only enhanced has replacement RBMedia')
    original=dict(app_files(*stock))
    prior=dict(app_files(*old))
    original_hash=hashes(stock)
    assert len(original)==119 and len(prior)==122
    full=profile in ('enhanced','full119')
    if profile in PROFILES[2:]:
        return (stock if full else _without_rb(stock,original_hash.copy())),original_hash
    files=original|prior
    if full:
        patches=overlay(files)
        if rear91:
            from oasis91_rear import candidate
            patches[TARGET]=candidate(patches[TARGET])
        if rear89:
            from oasis89_hot import reorder, SOURCE89, REORDERED89
            patches[TARGET]=reorder(patches[TARGET],SOURCE89)
            if sha256(patches[TARGET]).hexdigest()!=REORDERED89:
                raise ValueError('unverified overlay')
    else:
        # Keep stock BT. The raised consent control requires the paired A009 background,
        # native entry, sound routing and ownership changes from A009.
        patches={k.casefold():b for k,b in original.items() if k.casefold()=='/application/bt/dhabiggui_lit.gcf'}
        assert len(patches)==1
    for p,pin in DYNAMIC.items():
        b=p.read_bytes()
        assert sha256(b).hexdigest()==pin
        if p.name=='i30usb.dll':
            assert b'CarService' in b and b.count(bytes.fromhex('e323cc6dd52d1f2a280360a0e92efa04ab3664dd68fab3dd187f03d663feed6d'))==1
            assert all(n.encode('utf-16le') not in b for n in ('VID1:', 'VID23.PC','Swap58.PC','i30-aa-accel.opt'))
            assert all(n.encode('utf-16le') in b for n in ('i30lc50.dll','i30sf9.dll'))
        key='/application/navi/'+p.name
        if key not in {k.casefold() for k in files}:
            files['/Application/NAVI/'+p.name]=b
        patches[key]=b
    for k in files:
        if k.casefold() in patches:
            files[k]=patches.pop(k.casefold())
    assert not patches
    for path in files:
        if (path.casefold()=='/application/navi/nfdnavigui_lit.gcf' or
                full and path.casefold()=='/application/bt/dhabiggui_lit.gcf'):
            files[path]=identical_records(files[path])
    new={n:v for n,v in files.items() if n not in original}
    assert {n.casefold() for n in new}==OWNED
    pair=assemble(*stock,original,{n:v for n,v in files.items() if n in original and v!=original[n]},new)
    expect=hashes(pair)
    assert len(expect)==125 and expect=={n.casefold():sha256(b).hexdigest() for n,b in files.items()}
    assert (expect[TARGET]!=original_hash[TARGET])==full
    return (pair if full else _without_rb(pair,expect.copy())),expect


def check_ini(path, rollback):
    ini=ConfigParser(interpolation=None)
    ini.read_string(path.read_text(encoding='utf8'))
    assert all(ini.getint(c,'install')==int(c=='app') for c in ('bsp','app','acc','map','micom','bluetooth'))
    assert not any(ini.getint(c,'format') for c in ('app','map','acc'))
    assert not any(ini.getint('option',k) for k in ('partitioning','reset mode','new ui'))
    assert ini.has_section('del')==rollback
    if rollback:
        assert ini.getint('del','install')==1 and ini.getint('del','filecount')==6 and len(ini['del'])==8
        assert {ini['del'][f'file{i:02d}'].replace('\\','/').casefold() for i in range(1,7)}=={'/diska'+n for n in OWNED}


def rear89_root():
    directory('enhanced')  # check workspace and enabled assertions
    return HOME/'A010-enhanced-rear89-PC-HOLD'


def create(profile,*,rear89=False):
    dest=rear89_root() if rear89 else directory(profile)
    if dest.resolve()!=dest or (rear89 and profile!='enhanced'):
        raise ValueError('unexpected output')
    assert not dest.exists() and disk_usage(HOME).free>16*2**30
    assert digest(FOLLOW_DEST/'manifest.json')==FOLLOW_MANIFEST
    stock=read(OEM/'GD13MY',OFFICIAL)
    old=read(FOLLOW_DEST/'USB/GD13MY',FOLLOW_PINS)
    pair,expect=payload(profile,stock,old,rear89=rear89)
    if rear89:
        previous=directory('enhanced')/'installed.json'
        assert digest(previous)==PINS['enhanced'][1]
        prior=json.loads(previous.read_bytes())
        assert expect.keys()==prior.keys() and [n for n in prior if prior[n]!=expect[n]]==[TARGET]
    print(profile,'archive bytes',list(map(len,pair)),flush=True)
    rollback=profile in PROFILES[2:]
    opts={'a010_return':profile if rollback else None}
    dest.mkdir()
    archive=dest/'archive'
    archive.mkdir()
    for name,b in zip(ARCHIVE_NAMES,pair,strict=True):
        (archive/name).write_bytes(b)
    for name,b in derive(OEM,archive,**opts).items():
        (archive/name).write_bytes(b)
    check_ini(archive/'install.ini',rollback)
    usb=dest/'USB'
    usb.mkdir()
    maps=None
    if not rollback:
        maps=directory('full119')/'USB/COMMON'
        for n in range(3):
            item=maps/f'MAP.spd.{n:03}'
            if item.resolve()!=item or not item.is_file():
                raise ValueError('invalid private map')
            if not item.stat().st_file_attributes & 1:
                if rear89 or item.stat().st_nlink!=1:
                    raise ValueError('unexpected shared backing')
                item.chmod(0o444)
    info=stage_install(usb,OEM,inventory(OEM),archive,dest,pc_maps88=maps,**opts)
    assert len(info)==verify_copy(usb,info)==44
    assert hashes(load(usb/'GD13MY'))==hashes(pair)
    for name,obj in [('installed',expect),('manifest',{'files':info})]:
        (dest/(name+'.json')).write_bytes(json.dumps(obj,sort_keys=True,indent=2).encode())
    print(profile,[digest(dest/(n+'.json')) for n in ('manifest','installed')],flush=True)


if __name__=='__main__':
    for profile in sys.argv[1:]:
        create(profile)
