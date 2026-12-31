"""Stage only the independent .061 APP reserve, Gate 0 and benchmarks on the project PC."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from check_a011_pc_restore import reserve
from check_a011_readback import R13, record
from oasis88_package import HOME, OFFICIAL, PINS, directory, hashes
from oasis91_archive import ROOT, CHECKSUMS, inventory, sources, manifest, verify, _local, _regular

NAMES=('01_개선형_업데이트_USB용','02_기본형_PC보관용','03_순정복원_USB용',
       '04_전체복원_예비용','05_Gate0_진단도구','06_실기성능시험',
       '07_설치및복구설명서','08_무결성검사','09_최종시험결과')
DEST=ROOT.parent/'OASIS-A011-PC-HOLD'
LABEL='설치승인보류.md'
WARNING="""# OASIS A011 · PC 시험 자료 · 설치 승인 보류

이 폴더는 준비 중이다. 실물 USB 작성과 차량 실행을 승인하지 않는다.
용도별 내용물을 합치지 않는다. 기본형은 PC에서만 보관한다.

04는 순정 .061의 전체 APP 예비 자료다. 순정 관리자나 부트 영역을
독립 복구하는 도구가 아니다. 이 폴더만으로는 업데이트할 수 없다.
05와 06은 별도 진단 및 성능 시험 자료다. 각각 별도 승인이 필요하다.
""".encode('utf8')


def full_app():
    src=_local(directory('full119'))
    path=src/'installed.json'
    _regular(path)
    raw=path.read_bytes()
    pin=sha256(raw).hexdigest()
    if pin!=PINS['full119'][1] or any(record(p,R13)['rollback_pins'][1]!=pin
                                     for p in ('base','enhanced')):
        raise ValueError('incorrect factory inventory')
    payload={}
    archive=_local(src/'USB/GD13MY')
    for name,expected in zip(('APP.hdr','APP.spd.000'),OFFICIAL,strict=True):
        file=archive/name
        meta=_regular(file)
        if not 0<meta.st_size<32<<20:raise ValueError('unexpected component size')
        data=file.read_bytes()
        if sha256(data).hexdigest()!=expected:raise ValueError('wrong .061 component')
        payload['APP/'+name]=data
    stock=hashes(tuple(payload.values()))
    if len(stock)!=119 or stock!=json.loads(raw):
        raise ValueError('wrong .061 files')
    payload['stock119.json']=raw
    return payload


def authorized(folder):
    return _local(folder)==HOME.parent/'astra92'==Path(__file__).resolve().parents[2]/'Workspace/astra92'


def write_new(folder,name,data):
    path=folder/name
    if path.is_absolute() and path.is_relative_to(folder) and '..' not in path.parts:
        for d in reversed(path.parents):
            if d.is_relative_to(folder):
                if not d.exists():d.mkdir()
                _local(d)
        with path.open('xb') as f:
            if f.write(data)!=len(data):raise OSError('short write')
            f.flush()
            os.fsync(f.fileno())
        _regular(path)
        return
    raise ValueError('unexpected output')


def run(mode):
    if not __debug__ or os.name!='nt' or mode not in ('verify','stage') or not authorized(DEST.parent):
        raise ValueError('only the fixed PC workspace')
    kits=sources()
    inventory(ROOT,kits)
    files={NAMES[3]:full_app(),NAMES[4]:kits['04-Gate0'],NAMES[5]:kits['05-SW-AAC']}
    if mode=='stage':
        stage=DEST.with_name('OASIS-A011-PC-HOLD.preparing')
        if os.path.lexists(stage) or os.path.lexists(DEST):
            raise ValueError('never replace an existing package')
        reserve(DEST.parent,(8<<20)+sum(len(b) for role in files.values() for b in role.values()))
        stage.mkdir()
        _local(stage)
        write_new(stage,LABEL,WARNING)
        for name in NAMES:
            folder=stage/name
            folder.mkdir()
            if name in files:
                payload=files[name]
                for key,data in [*payload.items(),(CHECKSUMS,manifest(payload))]:
                    write_new(folder,key,data)
                verify(folder,payload)
        reserve(DEST.parent,0)
        _local(stage)
        stage.rename(DEST)
    root=_local(DEST)
    if {f.name for f in root.iterdir()}!=set(NAMES)|{LABEL}:
        raise ValueError('unexpected package roles')
    for name in NAMES:_local(root/name)
    _regular(root/LABEL)
    if (root/LABEL).read_bytes()!=WARNING:raise ValueError('missing HOLD label')
    checked={name:verify(root/name,expected) for name,expected in files.items()}
    return dict(physical=False,release=False,version=R13,stock_files=119,
                boot_recovery=False,checked=checked,not_checked=[n for n in NAMES if n not in files])


if __name__=='__main__':
    if len(sys.argv)!=2:raise ValueError('stage or verify')
    print(json.dumps(run(sys.argv[1]),indent=2))
