"""R14 enhanced PC replay. Only a new fixed HOLD directory, never a field medium."""
import json
from pathlib import Path
from shutil import disk_usage
import sys

from check_a011_r14 import R14, OEM, OFFICIAL, DRIVER, PIN, check_driver, receiver
from check_a011_pair import (HOME, assemble, hashes, PROJECTION_PIN, OWNED, folder, app_files, read,
                             check_ini, derive, inventory, stage_install, directory, ARCHIVE_NAMES)
from check_a011_readback import check, digest, record, DOC
from check_a011_r14_auth_path import checksum, negative
from check_a011_archive import reread, _local, _regular
from oasis89_delta import identify
from oasis_a011_device_contract import runtime_contract

DEST=HOME/'A011-R14-enhanced-recheck-PC-HOLD'
NOTES='PC-HOLD.txt'
NOTICE=('A011-R14 PC 시험 전용. 차량 설치 및 USB 제작 금지.\n'
        '최종 APP만으로 AA 인증 불가. 실폰 등록 및 복원 후방 응답 미통과.\n'
        '기존 PC52 시험 수신기 및 별도 인증 자료를 포함하지 않음.\n').encode('utf-8')


def write(path, data):
    with path.open('xb') as f:
        assert f.write(data)==len(data)


def original():
    source=folder('enhanced',R14)
    spec=record('enhanced',R14)
    for i,file in enumerate(('manifest.json','installed.json')):
        assert digest(source/file)==spec['pins'][i]
    return spec,json.loads((source/'manifest.json').read_bytes())['files'],json.loads((source/'installed.json').read_bytes())


def build():
    if not __debug__ or DEST.exists() or DEST.is_symlink() or DEST.resolve()!=DEST or disk_usage(_local(HOME)).free<(16<<30)+(450<<20):
        raise ValueError('require fresh PC folder and scratch margin')
    spec,expected,installed=original()
    projection=Path(__file__).resolve().parents[1]/'src/ce/ce_aa_projection.c'
    assert checksum(projection.read_bytes().replace(b'\r\n',b'\n'))==PROJECTION_PIN[R14]
    shared,report=receiver()
    old=json.loads((DOC/'oasis91/A011-R14.json').read_bytes())
    assert old['receiver']==json.loads(json.dumps(report)) and not old['release']
    stock=read(OEM/'GD13MY',OFFICIAL)
    pair,actual,meta=assemble('enhanced',stock,shared,R14)
    assert actual==installed==hashes(stock)|hashes(pair)
    assert set(actual)-set(hashes(stock))==OWNED and len(actual)==125
    assert identify(pair)==tuple(spec['archive']) and actual[DRIVER]==PIN
    assert json.loads(json.dumps(meta))=={k:v for k,v in spec.items() if k not in ('verified','pins')}
    check_driver('enhanced',pair)
    runtime_contract({path.casefold():blob for path,blob in app_files(*pair)},installed)
    dest=DEST
    dest.mkdir()
    _local(dest)
    write(dest/NOTES,NOTICE)
    archive=dest/'archive'
    archive.mkdir()
    for name,raw in zip(ARCHIVE_NAMES,pair,strict=True):
        write(archive/name,raw)
    for name,raw in derive(OEM,archive).items():
        write(archive/name,raw)
    check_ini(archive/'install.ini',False)
    usb=dest/'USB'
    usb.mkdir()
    result=stage_install(usb,OEM,inventory(OEM),archive,dest,pc_maps88=directory('full119')/'USB/COMMON')
    assert result==expected and len(result)==44
    for name,data in [('installed',actual),('manifest',{'files':result})]:
        write(dest/(name+'.json'),json.dumps(data,sort_keys=True,indent=2).encode())
    write(dest/'SHA256SUMS.txt',reread(usb,expected,source=True))


def verify():
    if not __debug__:raise ValueError('checks required')
    spec,expected,installed=original()
    base=_local(DEST)
    for name in (NOTES,'SHA256SUMS.txt','installed.json','manifest.json','oem-gate.json'):
        _regular(base/name)
    assert (base/NOTES).read_bytes()==NOTICE
    assert [digest(base/n) for n in ('manifest.json','installed.json')]==spec['pins']
    data=reread(base/'USB',expected,source=True)
    assert data==(base/'SHA256SUMS.txt').read_bytes()
    assert len(expected)==44 and len(installed)==125
    stock,source=check('enhanced',R14)
    assert source==installed and len(stock)==119
    pair=read(base/'USB/GD13MY',tuple(spec['archive']))
    assert stock|hashes(pair)==installed
    check_driver('enhanced',pair)
    files={path.casefold():blob for path,blob in app_files(*pair)}
    contract=runtime_contract(files,installed)
    raw=files[DRIVER]
    tested=negative(raw,installed,PIN)
    assert not tested['tls_started'] and not tested['media']
    return dict(version=R14,profile='enhanced',release=False,physical=False,phone=False,
                status='PC-HOLD',members=len(installed),files=len(expected),receiver=PIN,
                matches_r14=True,sums_sha256=checksum(data),archive=identify(pair),runtime=contract,
                rollback=spec['rollback'],origin=spec['pins'],arm=tested,
                blockers=['no device registration in APP','rollback camera','independent recovery'])


if __name__=='__main__':
    if sys.argv[1:]==['--build-pc-only']:
        build()
    elif sys.argv[1:]!=['--verify-only']:
        raise ValueError('build one private copy or verify it')
    print(json.dumps(verify(),indent=2))
