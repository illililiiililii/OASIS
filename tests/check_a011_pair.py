"""A011-R1 through R13, two .061 virtual APP-only kits per revision. No credentials or drive arguments."""
from hashlib import sha256
from pathlib import Path
import json
import sys

from check188_worker import a011_receiver
from check89_factory_cycle import selection
from check175_budget import AAC, UI, NEW, DIR, FOOTER, NAV, budget, sizes, LIMITED
from oasis88_package import (HOME, OEM, OFFICIAL, ARCHIVE_NAMES, OWNED, TARGET, directory,
                             read, load, app_files, hashes, check_ini, inventory, stage_install,
                             verify_copy, disk_usage, digest, derive, PINS)
from oasis89_delta import _stream_table, identify
from oasis91_rear import candidate, MEDIA95, SOURCE89
from oasis92_notice import opaque, PINS as NOTICES
from oasis91_runtime import interface, SYMBOLS, DYNAMIC, require_sw

VERSION='A011-R1'
R2='A011-R2'
R3='A011-R3'
R4='A011-R4'
R5='A011-R5'
R6='A011-R6'
R7='A011-R7'
R8='A011-R8'
R9='A011-R9'
R10='A011-R10'
R11='A011-R11'
R12='A011-R12'
R13='A011-R13'
R14='A011-R14'
INPUT13='d539045fd11543e78264a06cfac30180b94d4fe6b63d09e894aa963c80174ed6'
INPUT12='21d93b8c8c04c73ac0add74fc50b9d60bd1f72f2a504aa0dd654ebae98989c2b'
INPUT11='0dbae43a11e70e23cfcd5e39bc0e9d43729a27fe4bce621b397bd9c476fad091'
INPUT10='7eba8815b79d7b5514ffa9ea5c9b241031e86e2a3794d73808b58b88ecab1605'
DISPLAY10='2edcd96d3bb46234aeacf846023075606d335ff72df32e8282827e24c492fd48'
RADIO='/application/av/gddmedia.exe'
RADIO9='3401f40158a9af2e9b9091646a721104e477cd5bf20f806a859fdb95e81a8097'
RADIO10='3621f8d558d21290362164a16250803040d3490307566bed498cbf2b2df725e8'
INPUT9='d64c3250f02267236420da2299c07398baa709bbb0c8f30e09ebc19631c551fe'
BT='/application/bt/bthabigp.exe'
BT7='d154dc50d506e6ecbdef039a07a1ef77f1aa0a8ae57ecd90a034662da85a1202'
BT8='975a836d3f0b9eb9d638bf403292c014a6b0ec2c615364eec6eae27b9b6df941'
INPUT7='cf625a11058cf9515cc4402fb881459fa73351c97bacb649b69338d3c27b78e7'
DISPLAY7='fb9b5fc7c1ae5cd306b79e9f13634c75ab46cd9fa1310273ed79baac9f6b2560'
INPUT8='b8158d74ed8cb2cc7d4782a762c91090ce632441e742b41bdfe495b6ca05d7b9'
GROWTH7=1
DISPLAY='3329a4cadbdb54698ef3c7e4a3992ed3acff2d173f3c446b7f96486f2ae75ea3'
PREVIOUS={R2:VERSION,R3:R2,R4:R3,R5:R4,R6:R5,R7:R6,R8:R7,R9:R8,R10:R9,R11:R10,R12:R11,R13:R12,R14:R13}
PROJECTION_PIN={
    R5:'989ca09645271748627276b3fedd2bfcfa602f1a9fac450cf398eb38640d4595',
    R4:'a9546157296828db55e29e42e1f05b9f876c64befb2567274b789afd3cc53f5a',
    VERSION:'0a28809e821c6f72bb8b108573912901f522b2f4831cba107bdc4badcf67a2de',
    R3:'3983938574c4d5953bff143de7120ace5a7dd844add9df4f8961591fd223e2d4',
    R2:'be5e5f516b5470ac644a81c74ad151a4bb876d1dfbd89f36f4c5e472453f7cc6',
}
PROJECTION_PIN[R6]=PROJECTION_PIN[R5]
PROJECTION_PIN[R14]=PROJECTION_PIN[R13]=PROJECTION_PIN[R12]=PROJECTION_PIN[R11]=PROJECTION_PIN[R10]=PROJECTION_PIN[R9]=PROJECTION_PIN[R8]=PROJECTION_PIN[R7]=PROJECTION_PIN[R6]  # input to the pinned private composition
PREFIX='/application/navi/'
PROFILES=('base','enhanced')


def folder(profile,version=VERSION):
    if not __debug__ or version not in PROJECTION_PIN or profile not in PROFILES or HOME.resolve()!=HOME:
        raise ValueError('only fixed PC .061 builds')
    return HOME/f'{version}-{profile}-PC-HOLD'


def checksum(blob):
    return sha256(blob).hexdigest()


def sizing10():
    from oasis88_package import DOC
    source=(DOC/'oasis91/a011-r10-sizing.json').read_bytes().replace(b'\r\n',b'\n')
    assert checksum(source)=='96c36aa05f544df2464e5384450e8293a8117c2b1dcca30b3f0bc7210f2d2025'
    report=json.loads(source)
    assert report['version']==R10 and not any(report[k] for k in ('physical','release','installed','staged'))
    return report


def sizing11():
    from oasis88_package import DOC
    raw=(DOC/'oasis91/a011-r11-sizing.json').read_bytes().replace(b'\r\n',b'\n')
    assert checksum(raw)=='9b54f5c5d2f8d192b70860694234a6d181a97ae917aca0fb5d9a25a8506acafe'
    plan=json.loads(raw)
    assert plan['version']==R11 and not any(plan[k] for k in ('physical','release','installed','staged'))
    assert plan['modules']['i30usb.dll']==INPUT11 and plan['modules']['i30nav.dll']==DISPLAY10
    return plan


def sizing12():
    from oasis88_package import DOC
    raw=(DOC/'oasis91/a011-r12-sizing.json').read_bytes().replace(b'\r\n',b'\n')
    assert checksum(raw)=='618a5e5fd5b08fa14a2c7b6dbda96fd9fdc540f98f0bad54d185ffd276aa6032'
    plan=json.loads(raw)
    assert plan['version']==R12 and not any(plan[k] for k in ('physical','release','installed','staged'))
    assert plan['modules']==sizing11()['modules']|{'i30usb.dll':INPUT12}
    return plan


def sizing13():
    from oasis88_package import DOC
    from oasis_a011_receiver import CLIENT,GUARDED_VERSION
    def receipt(suffix,pin):
        raw=(DOC/'oasis91'/('a011-r12-version-event'+suffix+'.json')).read_bytes().replace(b'\r\n',b'\n')
        assert checksum(raw)==pin
        data=json.loads(raw)
        assert not data['physical'] and not data['installed']
        return data
    plan=receipt('-sizing','ba793ff53018e97e23c3d6b0399721a8dddd877c7e4d29e1f1a356f967e53cff')
    usb=receipt('','6ed31901a181df03da1c35eb8bdf3688a150ee10406ae9723984db5779c1c583')
    session=receipt('-session','53a4cd92c345756415d116a2e69c04fc5cb0e3dbbbf663ef78e091261933905e')
    pressure=receipt('-pressure','451cbc344165da58ca54f4ca0c8196f894e3be1d4060afc64e2bbbc18905f08e')
    old=sizing12()
    assert plan['version']==pressure['revision']=='A011-R12-version-event'
    assert not plan['staged'] and not any(p['release'] for p in (usb,plan,session))
    assert usb['baseline']==INPUT12 and usb['modules']==plan['modules']==old['modules']|{'i30usb.dll':INPUT13}
    assert plan['sources']==usb['sources']==session['sources']==old['sources']|{CLIENT:GUARDED_VERSION}
    paths=session['session']['paths']
    assert len(paths)==4 and all(p['video_ack']==p['video']==12 and p['released'] and p['granted'] for p in paths)
    assert (pressure['matched'],pressure['normal_pass'],pressure['video_ack'])==(21,19,1044)
    assert all(p['resources_released'] and p['refusals']==99 for p in pressure['failures'])
    return plan


def verify_handoff(raw,version=R6):
    if version not in (R6,R7,R8,R9,R10,R11,R12,R13,R14):
        raise ValueError('matched handoff release required')
    size,pin=(33280,DISPLAY7) if version in (R7,R8,R9) else (33280,DISPLAY)
    if version in (R10,R11,R12,R13,R14):size,pin=33792,DISPLAY10
    assert len(raw)==size and checksum(raw)==pin
    assert all((name+'\r\n\0').encode('utf-16le') in raw for name in ('O62 park','O62 resume'))


def check_delta(version,profile,before,after,changed):
    display=version==R6
    if version==R14:
        from check_a011_r14 import DRIVER,PIN
        from check_a011_r14_warning import DISPATCH_PIN as warning
        updates={DRIVER:PIN}
        assert profile in PROFILES and before['files'][DRIVER]==INPUT13
        assert before['files'][PREFIX+'i30nav.dll']==DISPLAY10
        if profile=='enhanced':
            assert before['files'][BT]==BT8 and before['files'][RADIO]==RADIO10
            updates[RADIO]=warning
        assert changed==updates.keys() and after['files']==before['files']|updates
    elif version in (R11,R12,R13):
        old,new={R11:(INPUT10,INPUT11),R12:(INPUT11,INPUT12),R13:(INPUT12,INPUT13)}[version]
        assert profile in PROFILES
        driver=PREFIX+'i30usb.dll'
        assert changed=={driver} and before['files'][driver]==old
        assert after['files']==before['files']|{driver:new}
        assert after['files'][PREFIX+'i30nav.dll']==DISPLAY10
        if profile=='enhanced':
            assert after['files'][BT]==BT8 and after['files'][RADIO]==RADIO10
    elif version==R10:
        assert profile in PROFILES
        driver,screen=PREFIX+'i30usb.dll',PREFIX+'i30nav.dll'
        assert before['files'][driver]==INPUT9 and before['files'][screen]==DISPLAY7
        updates={driver:INPUT10,screen:DISPLAY10}
        if profile=='enhanced':
            assert before['files'][BT]==BT8
            updates[RADIO]=RADIO10
        assert set(updates)==changed and after['files']==before['files']|updates
    elif version==R9:
        assert profile in PROFILES
        driver=PREFIX+'i30usb.dll'
        assert changed=={driver} and before['files'][driver]==INPUT8
        assert after['files']==before['files']|{driver:INPUT9}
        assert after['files'][PREFIX+'i30nav.dll']==DISPLAY7
        if profile=='enhanced':assert after['files'][BT]==BT8
    elif version==R8:
        assert profile in PROFILES
        enhanced=profile=='enhanced'
        driver=PREFIX+'i30usb.dll'
        assert changed==({driver,BT} if enhanced else {driver})
        assert before['files'][driver]==INPUT7
        assert after['files']==before['files']|{driver:INPUT8}|({BT:BT8} if enhanced else {})
        assert after['files'][PREFIX+'i30nav.dll']==DISPLAY7
    elif version==R7:
        assert changed=={PREFIX+'i30nav.dll',PREFIX+'i30usb.dll'}
        assert after['files'][PREFIX+'i30nav.dll']==DISPLAY7
        assert after['files'][PREFIX+'i30usb.dll']==INPUT7
    else:
        assert changed=={PREFIX+('i30nav.dll' if display else 'i30usb.dll')}
    assert all(after[k]==before[k] for k in ('rollback','rollback_pins','changes','retained'))
    extra=3 if version==R10 else 1 if version in (R8,R13) else GROWTH7 if version==R7 else 2 if display else 0
    assert after['owned_clusters']==before['owned_clusters']+extra
    # In enhanced mode the peak precedes the last owned files. The
    # conditional rollback no longer contains any of the six owned files.
    shifts=dict(install=extra if profile=='base' else 0,before_release=extra,
                no_release=extra,conditional_restore=0)
    if version==R10 and profile=='enhanced':
        # Guarded AV grows by one cluster, replaced by stock on rollback.
        shifts.update(install=1,before_release=4)
    assert before['stages'].keys()==after['stages'].keys()==shifts.keys()
    for stage,shift in shifts.items():
        prior=before['stages'][stage]
        assert after['stages'][stage]==dict(peak=prior['peak']+shift,margin=prior['margin']-shift),stage


def integration(version=VERSION):
    shared,checks=a011_receiver(handoff=version in (R6,R7,R8,R9,R10,R11,R12,R13),r7=version in (R7,R8,R9,R10,R11,R12,R13),
                               r8=version in (R8,R9,R10,R11,R12,R13),r9=version in (R9,R10,R11,R12,R13),
                               swipe=version in (R10,R11,R12,R13),retry=version in (R10,R11,R12,R13),
                               display_retry=version in (R11,R12,R13),retry_read=version in (R11,R12,R13),
                               wave_open=version in (R12,R13),version_return=version in (R12,R13),
                               version_event=version==R13)
    if version in (R11,R12,R13):
        plan={R11:sizing11,R12:sizing12,R13:sizing13}[version]()
        assert {k:checksum(v) for k,v in shared.items()}==plan['modules']
        assert checks['composition']==plan['sources']
    if version==R10:
        assert checksum(shared['i30usb.dll'])==INPUT10
        assert checks['composition']==sizing10()['sources']
    if version==R9:
        assert checks['composition']['ce_aa_projection.c']=='b6e1bf7a4aa724e02be0eeefa84f658504bab178164cd3076f889fe1470e1a77'
    if version in (R7,R8,R9):
        assert checksum(shared['i30usb.dll'])==(INPUT9 if version==R9 else INPUT8 if version==R8 else INPUT7) and checks['composition']
    if version in (R6,R7,R8,R9,R10,R11,R12,R13):
        verify_handoff(shared['i30nav.dll'],version)
        checks['display']=['route62','transition83','present109']
    assert not any(checks[k] for k in ('release','physical','installed'))
    assert len(checks['usb_cases'])==26 and checks['controls']==10
    assert set(shared)=={'i30usb.dll','i30aa.exe','i30nav.dll'}
    assert all(len(b)==checks['sizes'][name] for name,b in shared.items())
    assert all(x.encode('utf-16le') not in shared['i30usb.dll']
               for x in ('VID1:', 'VID23.PC','Swap58.PC','i30sf48.dll'))
    prior={p.name:p.read_bytes() for p in DYNAMIC if p.name in SYMBOLS}
    require_sw(shared['i30usb.dll'],prior)
    aac=(DIR/'i30lc50.dll').read_bytes()
    assert checksum(aac)==NEW
    interface(aac,SYMBOLS['i30lc50.dll'])
    return {PREFIX+k:v for k,v in shared.items()}|{AAC:aac},checks


def assemble(profile,original,shared,version=VERSION):
    enhanced=profile=='enhanced'
    _,sources,pins,archives,changed=selection(enhanced)
    up,back=sources
    for src,hashes_expected in zip(sources,pins,strict=True):
        assert src.resolve()==src
        assert tuple(digest(src/(k+'.json')) for k in ('manifest','installed'))==hashes_expected
    base=read(up/'USB/GD13MY',archives[0])
    undo=read(back/'USB/GD13MY',archives[1])
    check_ini(back/'USB/GD13MY/install.ini',True)
    stock=hashes(original)
    assert len(stock)==119 and json.loads((back/'installed.json').read_bytes())==stock
    source=json.loads((up/'installed.json').read_bytes())
    assert stock|hashes(base)==source and hashes(base).keys()==changed|OWNED
    patches=shared.copy()
    if enhanced:
        if version in (R8,R9,R10,R11,R12,R13,R14):
            from check_a011_bt_owner import blobs
            previous,patched=blobs()
            assert checksum(previous)==source[BT]==BT7 and checksum(patched)==BT8
            assert len(patched)==len(previous)==646656
            patches[BT]=patched
        if version in (R10,R11,R12,R13,R14):
            from check_a011_radio import blobs as radio_blobs
            radio,guarded,nav,bt=radio_blobs()
            assert checksum(radio)==source[RADIO]==RADIO9 and checksum(guarded)==RADIO10
            assert checksum(nav)==UI and checksum(bt)==BT8 and len(guarded)==635904
            if version==R14:
                from check_a011_r14_warning import build as rear_build
                guarded=rear_build(dispatch=True)
            patches[RADIO]=guarded
        padded=FOOTER[0].read_bytes()
        assert checksum(padded)==FOOTER[1] and not any(padded[6205952:])
        patches[NAV]=padded[:6205952]
        assert checksum(patches[NAV])==UI
        root=directory('enhanced')
        assert root.resolve()==root and digest(root/'installed.json')==PINS['enhanced'][1]
        raw=load(root/'USB/GD13MY')
        assert hashes(raw)==json.loads((root/'installed.json').read_bytes())
        media,=[b for k,b in app_files(*raw) if k.casefold()==TARGET]
        assert checksum(media)==SOURCE89
        patches[TARGET]=opaque(candidate(media))
        assert checksum(patches[TARGET])==NOTICES[MEDIA95]
    pair=_stream_table(base,changed|OWNED,patches)
    delta=hashes(pair)
    expected=stock|delta
    assert expected==source|{k:checksum(b) for k,b in patches.items()}
    assert len(expected)==125 and delta.keys()==changed|OWNED
    assert {k for k in stock if stock[k]!=expected[k]}==changed
    assert (TARGET in delta)==enhanced and (enhanced or stock[NAV]!=expected[NAV])
    assert expected[AAC]==NEW
    for p,pin in DYNAMIC.items():
        if p.name=='i30sf9.dll':assert expected[PREFIX+p.name]==pin
    restore=hashes(undo)
    assert restore=={k:stock[k] for k in changed}
    assert {k:v for k,v in (expected|restore).items() if k not in OWNED}==stock
    old,update,down=map(sizes,(original,pair,undo))
    present=old|update
    retained={k:v for k,v in present.items() if k not in OWNED}
    stages=dict(install=budget(old,update),before_release=budget(present,{}),
                no_release=budget(present,down),conditional_restore=budget(retained,down))
    assert min(stages[k]['margin'] for k in ('install','before_release','conditional_restore'))>=0
    return pair,expected,dict(profile=profile,stock=len(stock),installed_files=len(expected),
           changes=len(delta),retained=len(stock)-len(changed),owned_clusters=sum(present[k] for k in OWNED),
           rollback_files=len(restore),rollback=back.name,rollback_pins=pins[1],
           restored_inventory=len(stock),stages=stages,clusters_limit=LIMITED,
           restore_release_proven=False,files={k:expected[k] for k in sorted(patches)},
           archive=identify(pair),bytes=list(map(len,pair)))


def stage(profile,pair,expected,source,version=VERSION):
    dest=folder(profile,version)
    assert dest.resolve()==dest and disk_usage(HOME).free>16<<30
    dest.mkdir()
    if version==R14:
        from check_a011_r14_stage import compress_empty
        compress_empty(dest)
    archive=dest/'archive'
    archive.mkdir()
    for name,b in zip(ARCHIVE_NAMES,pair,strict=True):
        (archive/name).write_bytes(b)
    for name,b in derive(OEM,archive).items():
        (archive/name).write_bytes(b)
    check_ini(archive/'install.ini',False)
    usb=dest/'USB'
    usb.mkdir()
    refs=directory('full119')/'USB/COMMON'
    info=stage_install(usb,OEM,source,archive,dest,pc_maps88=refs)
    assert len(info)==verify_copy(usb,info)==44
    assert identify(load(usb/'GD13MY'))==identify(pair)
    for name,obj in [('installed',expected),('manifest',{'files':info})]:
        with (dest/(name+'.json')).open('xb') as f:
            f.write(json.dumps(obj,sort_keys=True,indent=2).encode())
    return dict(verified=44,pins=[digest(dest/(n+'.json')) for n in ('manifest','installed')])


def build(version=VERSION):
    if version==R14:raise ValueError('separate R14 evidence gate required')
    if not __debug__ or any(folder(p,version).exists() for p in PROFILES):
        raise ValueError('require two unused PC destinations and enabled assertions')
    assert disk_usage(HOME).free>16<<30
    projection=Path(__file__).resolve().parents[1]/'src/ce/ce_aa_projection.c'
    if checksum(projection.read_bytes().replace(b'\r\n',b'\n'))!=PROJECTION_PIN[version]:
        raise ValueError('projection source does not match requested revision')
    shared,checks=integration(version)
    print('strict receiver',checks['sizes'],file=sys.stderr,flush=True)
    original=read(OEM/'GD13MY',OFFICIAL)
    jobs={p:assemble(p,original,shared,version) for p in PROFILES}
    if version in PREVIOUS:
        from check_a011_readback import record as prior_record
        assert checks['sizes']['i30usb.dll']==(254976 if version==R13 else 254464 if version in (R10,R11,R12) else 253440 if version in (R8,R9) else 252928 if version==R7 else 252416)
        for profile,(_,expected,meta) in jobs.items():
            old=prior_record(profile,PREVIOUS[version])
            prior=folder(profile,PREVIOUS[version])/'installed.json'
            assert prior.resolve(strict=True)==prior and digest(prior)==old['pins'][1]
            previous=json.loads(prior.read_bytes())
            assert previous.keys()==expected.keys()
            check_delta(version,profile,old,json.loads(json.dumps(meta)),
                        {k for k in expected if expected[k]!=previous[k]})
    if version in (R10,R11,R12,R13):
        plan={R10:sizing10,R11:sizing11,R12:sizing12,R13:sizing13}[version]()
        assert plan['sizes']==checks['sizes']
        for profile,(pair,_,row) in jobs.items():
            previous=plan['profiles'][profile]
            assert previous['stages']==row['stages'] and row['owned_clusters']==previous['owned_clusters']==(5724 if version==R13 else 5723)
            assert previous['archive_bytes']==list(map(len,pair))
    source=inventory(OEM)
    profiles={}
    for p,(pair,expected,record) in jobs.items():
        print('stage',p,record['stages'],file=sys.stderr,flush=True)
        profiles[p]=record|stage(p,pair,expected,source,version)
    return dict(version=version,release=False,physical=False,virtual_install_verified=False,
                receiver=checks,profiles=profiles)


if __name__=='__main__':
    choices={'--pc-pair':VERSION,'--pc-r2':R2,'--pc-r3':R3,'--pc-r4':R4,'--pc-r5':R5,'--pc-r6':R6,'--pc-r7':R7,'--pc-r8':R8,'--pc-r9':R9,'--pc-r10':R10,'--pc-r11':R11,'--pc-r12':R12,'--pc-r13':R13}
    if len(sys.argv)!=2 or sys.argv[1] not in choices:
        raise ValueError('no user specified output or media')
    print(json.dumps(build(choices[sys.argv[1]]),indent=2))
