"""Edition-bound A010 PC evidence. No update or recovery media output."""
import json
from hashlib import sha256
import re

from oasis61_field import _local
from oasis88_package import HOME, DOC, PINS, PARTNERS, TARGET, OWNED
from gates45_check import baseline

PROFILE_HASH='31b3428bbbe334ff7b802a7ed33c468ecd391b1dc7b67dfd73910fd02318066e'


def reference(edition):
    if not __debug__ or edition not in PARTNERS:
        raise ValueError('기본형 또는 개선형 확인 필요')
    raw=(DOC/'oasis88/profiles.json').read_bytes()
    if sha256(raw).hexdigest()!=PROFILE_HASH:
        raise ValueError('A010 기준 파일 손상')
    profiles=json.loads(raw)
    for kind in (edition,PARTNERS[edition]):
        item=profiles[kind]
        if (item['manifest'],item['installed'])!=PINS[kind]:
            raise ValueError('프로필 불일치')
    target=profiles[edition]['inventory']
    stock=baseline()['stock_app']
    if (target.keys()!=stock.keys()|OWNED or profiles[PARTNERS[edition]]['inventory']!=stock
            or (target[TARGET]==stock[TARGET])!=(edition=='base')):
        raise ValueError('복원 짝 불일치')
    return target


def visit88(edition,name):
    if not re.fullmatch('[A-Za-z0-9]{3,20}',name):
        raise ValueError('기록 번호 오류')
    reference(edition)
    return _local(HOME)/('A010-'+edition+'-'+name)


def edition_for(job):
    match=re.fullmatch('A010-(base|enhanced)-([A-Za-z0-9]{3,20})',job.name)
    if not match or visit88(*match.groups())!=job:
        raise ValueError('A010 현장 기록 위치 불일치')
    return match[1]


CYCLE_HASH='a662a1e0e2215558bf45b1779d5932440989ca42730315523f0754f02835cfc6'


def pc_limits(edition):
    """This is PC evidence, never a measurement of the connected head unit."""
    if edition not in PARTNERS:
        raise ValueError('먼저 설치 구성을 확인하세요.')
    raw=(DOC/'oasis88/cycle88.json').read_bytes()
    if sha256(raw).hexdigest()!=CYCLE_HASH:
        raise ValueError('가상 설치·복원 증빙 불일치')
    facts=json.loads(raw)
    rows=[]
    for name,title in [('install','설치'),('restore','복원')]:
        sample=facts[edition+'_'+name]
        usage=sample['applied']['budget']['0']
        rows.append(f"  {title} 중 최소 여유 {usage['min_free']/2**20:.2f} MiB · RBMedia 연속 배치 끊김 {sample['rbmedia_breaks']}곳")
    return '\n'.join(['가상 CE 시험값 · 실물 여유 및 배치 별도 확인', *rows,
        '복원은 PC에서 준비 상태를 모의했습니다. 파일 일치만으로 배치와 기능 복귀를 판정하지 마세요.',
        '중단 위험 · 설치 표식이 사라진 뒤에도 쓰기 21건이 남았습니다.',
        '후방 초기 경고문·가이드선, Explorer 정상 복귀, 관리자 장애 복구가 미확인입니다. 장착 보류'])


def departure88(edition,manual):
    from oasis88_audit import audit
    reference(edition)
    # Fail on a change to any bundle, including sibling or paired rollback.
    regenerated=(json.dumps(audit(),sort_keys=True,indent=2)+'\n').encode()
    if sha256(regenerated).hexdigest()!=PROFILE_HASH:
        raise ValueError('A010 원본 손상')
    target='기본형 · RBMedia 순정 보존' if edition=='base' else '개선형 · RBMedia 교체'
    rollback='118개 보존형 · 순정 RBMedia 해시와 배치 확인 필수' if edition=='base' else '119개 전체형 · RBMedia 포함'
    return '\n'.join([f'내수 설명서 일치   {manual}', 'D 진단 전용, I 설치 전용, R 복원 전용. 기존 Gate 0은 별도 보존',
                      'I  A010 '+target+' · 설치 후 APP 125개', 'R  '+rollback+' · 복원 후 순정 119개',
                      pc_limits(edition),
                      '두 구성의 복원본을 혼용하지 마세요. 순정 관리자 동작 필수',
                      '버전별 해시 대조는 설치 승인이 아닙니다. 실물 I·R 작성과 삽입 보류'])
