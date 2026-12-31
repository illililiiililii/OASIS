"""Freeze one non-installable R13 PC evidence set. Only the fixed local HOLD folder is accepted."""
from hashlib import sha256
import json
import os
import shutil
import sys

from check_a011_hold_inventory import (expected,summary,described,inspect_tree,directories,
                                        unique_size,authorized,DEST,NAMES,BUILD,R13)
from check_a011_hold_kits import run as check_kits
from check_a011_hold_snapshot import specs,plan
from check_a011_reserve import write_new,reserve
from check_a011_wim import program,invoke,verify,_regular,_local,digest
from check_a011_readback import record,REVISIONS

CONTROL='04f7272ff2735f54ee03062bbf2911459e79eec2c07bc2e21c3d4499ce474e2f'
PROOF_COMMIT='9aa89cb5902f4c455d619ed596ae5ae7dc3d509c'
ARCHIVE=DEST.with_name('OASIS-A011-R13-PC-HOLD.wim')
SIDECAR=ARCHIVE.with_suffix('.wim.sha256')
HASHES='SHA256SUMS.txt'
ABOUT='R13-HOLD.json'
NOTE='검증범위.md'
HEADROOM=96<<20
LISTING='3a06df861fb9fbe185bd23119168f1f59714987886877e931fa1d6da182bcdbb'
INSTRUCTIONS="""# OASIS A011-R13 PC 시험 후보 · 설치 승인 보류

**차량 설치, 업데이트 매체 제작, 물리 DSP 실행을 승인하지 않는다.**
이 묶음은 R13 기술 감사와 가상 복원 검증에 사용한 판본을 보존한다.
순정 관리자가 시작되지 않을 때의 독립 복구 수단은 확보되지 않았다.
가상 후방카메라의 첫 영상에서 경고문과 가이드선이 빠진 기록이 있다.
따라서 이 자료만으로 차량 장착이나 설치를 진행하면 안 된다.

01은 개선형 시험본, 02는 PC 별도 보관 기본형이다. 03은 01 전용 차분 복원본이다.
04는 순정 APP 전체의 예비 파일이다. 관리자를 대신 시작할 수 없다.
05 진단과 06 성능 시험은 각각 별도 작업이다. USB 폴더를 합치지 않는다.
07의 현장 지침과 09의 실패 기록을 먼저 확인한다. 실제 하드웨어 검증은 별도다.

## 파일 확인

압축 보관본과 같은 위치의 .wim.sha256에서 WIM 자체의 SHA-256을 확인한다.
충분한 공간에 파일로 풀어 검사한다. 디스크나 파티션에 이미지를 적용하지 않는다.
08의 SHA256SUMS.txt는 상위 폴더 기준 상대 경로에 대응한다.
목록 자기 자신을 제외한 모든 파일을 포함하며, 빈 파일도 삭제하면 안 된다.
목록 자체의 해시는 별도의 Git 검산 기록에서 확인한다.
원본과 다른 파일, 알 수 없는 추가 파일, 누락 또는 오류가 있으면 사용을 중단한다.

## 판정 범위

설치 및 복원 시험은 개선형 가상 CE 정상 메뉴 기준이다. 복원 완료 이후 119개
파일의 내용이 맞아도 원래 저장 위치나 후방 응답 시간의 복구를 보장하지 않는다.
가상폰의 임시 시험 수신기, 독립 ARM 비교 및 배포용 수신기를 구분한다.
후속 RAM 전용 시험 수정은 이 보관본에 반영하지 않았다.
""".encode('utf8')


def base_files():
    items=expected()
    extra=specs(plan())
    if items.keys() & extra.keys():raise ValueError('overlapping roles')
    items.update(extra)
    if len(items)!=195 or sha256(summary(items)).hexdigest()!=CONTROL:
        raise ValueError('different R13 components')
    return items


def build_info():
    components={}
    for name in ('enhanced','base'):
        data=record(name,R13)
        components[name]=dict(archive=data['archive'],pins=data['pins'],
                               stock_rollback_manifests=data['rollback_pins'],
                               members=len(data['files']),rollback_files=data['rollback_files'])
    return dict(version=R13,stock='GD13MY.KOR.SOP.00.061',build_commit=BUILD,
                build_receipt_sha256=REVISIONS[R13],evidence_commit=PROOF_COMMIT,
                evidence_scope='R13 menu tests, virtual peer through 2228, selected ARM trials',
                role_names=NAMES,components=components,restore_for='enhanced',
                physical_dsp=False,usb_written=False,release=False,installation_approved=False,
                pc_ready=False,field_ready=False,verdict='HOLD',initial_inventory=CONTROL)


def assemble(items,metadata):
    if (len(items)!=195 or sha256(summary(items)).hexdigest()!=CONTROL or
            any(k.split('/')[0]==NAMES[7] for k in items)):
        raise ValueError('require exact approved PC evidence inputs')
    payload={ABOUT:(json.dumps(metadata,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode(),
             NOTE:INSTRUCTIONS}
    prefix=NAMES[7]+'/'
    with_info=items|{prefix+k:described(v) for k,v in payload.items()}
    payload[HASHES]=summary(with_info)
    all_files=with_info|{prefix+HASHES:described(payload[HASHES])}
    return payload,all_files


def capacity(folder,remaining):
    reserve(folder,remaining+HEADROOM)


def wrapper(path):
    return (digest(path)+'  '+path.name+'\n').encode('ascii')


def run(action):
    if (not __debug__ or os.name!='nt' or not authorized(DEST.parent) or
            action not in ('--plan','--stage-pair','--stage-info','--verify-folder','--archive','--verify')):
        raise ValueError('fixed PC HOLD assembly only')
    _local(DEST)
    base=base_files()
    current={k:v for k,v in base.items() if k.split('/')[0] not in NAMES[:2]}
    missing=sum(n for key,(n,h) in base.items() if key not in current)
    data,all_files=assemble(base,build_info())
    report=dict(version=R13,physical=False,release=False,installation_approved=False,
                build=BUILD,scope=action,listing=sha256(data[HASHES]).hexdigest(),
                folder_files=len(all_files),unique=unique_size(all_files),archive=None)
    if report['listing']!=LISTING or report['folder_files']!=198:
        raise ValueError('R13 metadata changed')
    pending=ARCHIVE.with_suffix('.building.wim')
    if action not in ('--verify-folder','--verify') and any(os.path.lexists(p) for p in (ARCHIVE,SIDECAR,pending)):
        raise ValueError('preserve existing archive')
    if action in ('--plan','--stage-pair'):
        inspect_tree(DEST,current,NAMES)
        capacity(DEST,missing+report['unique'])
        if action=='--plan':return report
        pair=check_kits('stage-pair')
        assert not pair['release'] and not pair['installation_approved']
        inspect_tree(DEST,base,NAMES)
        report['pair']=pair['checked']
    elif action=='--stage-info':
        inspect_tree(DEST,base,NAMES)
        capacity(DEST,report['unique'])
        root=_local(DEST/NAMES[7])
        if list(root.iterdir()):raise ValueError('preserve prior record')
        for name,raw in data.items():write_new(root,name,raw)
        inspect_tree(DEST,all_files)
    elif action=='--verify-folder':
        inspect_tree(DEST,all_files)
    else:
        inspect_tree(DEST,all_files)
        exe=program()
        if action=='--archive':
            capacity(DEST,report['unique'])
            if os.path.lexists(pending):raise ValueError('archive path occupied')
            invoke(exe,DEST,'a','-twim','-mx=1','-bso0','-bsp0',pending,'.')
            reserve(DEST,0)
            checked=verify(exe,pending,all_files,directories(all_files))
            if not report['unique']<=checked['archive_bytes']<=report['unique']+(32<<20):
                raise ValueError('unexpected single-instance archive size')
            inspect_tree(DEST,all_files)
            pending.rename(ARCHIVE)
            seal=wrapper(ARCHIVE)
            if not seal.startswith(checked['sha256'].encode('ascii')):raise ValueError('archive changed')
            write_new(DEST.parent,SIDECAR.name,seal)
        else:
            checked=verify(exe,ARCHIVE,all_files,directories(all_files))
        _regular(SIDECAR)
        if SIDECAR.read_bytes()!=(checked['sha256']+'  '+ARCHIVE.name+'\n').encode('ascii'):
            raise ValueError('missing archive receipt')
        report['archive']=checked
    reserve(DEST,0)
    report['free']=shutil.disk_usage(DEST).free
    return report


if __name__=='__main__':print(json.dumps(run(*sys.argv[1:]),indent=2,allow_nan=False))
