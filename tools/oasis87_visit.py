"""Korean PC console for a separate diagnostic disk. Installation is never authorized here."""
import json
from pathlib import Path
import re
import subprocess
import sys
from oasis86_brief import brief
from oasis86_visit import _assess,_chain
from oasis86_offline import verify
from gates47_results import inventory
from oasis87_media import STAGES,ROOT,LOG,action,disk,evidence,kit,system,_local,seal,_read,observed,clock_evidence,observation,write_new

ACTIONS={'1':'issue','2':'check','3':'A','4':'B','5':'review','6':'form','7':'chain','8':'detect','9':'panel'}


def describe(report,raw=None):
    lines=[brief(report)]
    if raw is not None and 'gate' in report and 'verified' not in report:
        try:
            listed=inventory(raw.decode('ascii').splitlines())
        except (ValueError,UnicodeError):
            listed={}
        if '/application/ucomh_new.up' in listed:
            lines.append('중단  이전 관리자 사본 UComH_New.up 잔존. install.a가 없어도 완료로 보지 마세요.')
            lines.append('파일을 삭제하거나 다른 USB로 바꾸지 말고 전원과 정비 기록을 보존하세요.')
    if raw is None or 'verified' not in report:
        return '\n'.join(lines)
    geom=report['gate']['screen']
    if geom==dict(width=1600,height=480):
        lines.append('GD .061 기본면 1600×480과 일치. 보이는 화면 800×480과 양쪽 터치를 별도 확인하세요.')
    try:
        stamps,ticks,elapsed,consistent=clock_evidence(raw)
    except (ValueError,KeyError,OverflowError):
        lines.append('중단  본체 UTC 미설정 또는 시각 기록 오류. 순정 시계와 기준 시각을 확인하세요.')
        return '\n'.join(lines)
    for name,x in zip(('시작','종료'),stamps):
        bias='미확인' if x['bias'] is None else str(x['bias'])+'분'
        lines.append(f"{name}  UTC {x['utc']}   본체 {x['local']}   bias {bias}")
    lines.append(f'진단 경과  타이머 {ticks:,} ms   UTC {elapsed:,} ms')
    if not consistent:
        lines.append('중단  본체 UTC가 진단 타이머와 다르게 진행됐습니다. 기준 시각과 재대조가 필요합니다.')
    if not all(x['korean_offset'] for x in stamps):
        lines.append('중단  한국 시간대와 불일치. 임의로 9시간 보정하지 마세요.')
    lines.append('기준 시계와 실제 UTC 대조 필요. 본체 시각을 변경하지 않습니다.')
    return '\n'.join(lines)


def checked_evidence(job,stage):
    files,report=evidence(job,stage)
    if _read(job/(stage+'.sealed'))!=seal(job,stage,files):
        raise ValueError('원본 이중 채취 또는 봉인 불일치')
    return files,report


def assessment(job,stage,bundles):
    phase=STAGES[stage]
    item,raw=observed(job/phase,phase)
    if raw!=bundles[stage][0][LOG]:
        raise ValueError('시점 대조 중 변경')
    perf=[job/'SW',job/'AAC'] if stage=='G1' else [None,None]
    return _assess(item,phase,job/(phase+'.json'),*perf),raw


def task(job,cmd,stage):
    if cmd=='panel':
        if not stage.startswith('G'):
            raise ValueError('순정 검사 단계 필요')
        files,item=checked_evidence(job,stage)
        print(describe(item,files[LOG]))
        if 'verified' not in item or item.get('blockers',[]) not in ([],['screen_unconfirmed']):
            raise ValueError('해제 불가능한 중단 사유')
        print('외부 기준 시계에서 시작 전에 기록한 UTC가 있어야 합니다.')
        print('GD13MY.KOR.SOP.00.061, 실제 800×480, 양쪽 끝과 터치 정상, RTC 유지 확인 필요')
        if input('직접 확인한 경우에만 화면시각확인 입력  ')!='화면시각확인':
            raise ValueError('미확인')
        start=input('현장 기록의 시작 UTC  YYYY-MM-DD HH:MM:SS  ')
        proof=observation(stage,files[LOG],start)
        write_new(job/(stage+'.panel'),json.dumps(proof).encode('ascii'))
        print('기록 저장. 승인 또는 설치 권한은 부여되지 않습니다.')
        return
    if cmd in ('form','chain'):
        names=list(STAGES) if cmd=='chain' else (['G1','SW','AAC'] if stage=='G1' else [stage])
        bundles={n:checked_evidence(job,n) for n in names}
        if cmd=='chain':
            initial,first=assessment(job,'G1',bundles)
            if initial.get('decision')!='TECHNICAL_REVIEW_ONLY':
                initial.update(decision='STOP',stopped_at=STAGES['G1'])
                print(describe(initial,first))
                return
            def grouped(folder,phase):
                group=next(k for k in bundles if STAGES[k]==phase)
                current,raw=observed(folder,phase)
                if raw!=bundles[group][0][LOG]:
                    raise ValueError('이력 대조 중 변경')
                return current,raw
            print(brief(_chain(job,job,grouped)))
        else:
            if not stage.startswith('G'):
                raise ValueError('점검표는 G1~G4만 지원')
            print(describe(*assessment(job,stage,bundles)))
        return
    if cmd=='review':
        files,report=checked_evidence(job,stage)
        print(describe(report,files.get(LOG)))
        return
    letter=input('전용 진단 USB 문자 (예 F)  ').strip().upper()
    desc=disk(letter)
    root=Path(desc['volume'])
    model=''.join(c for c in desc['model'] if c.isprintable())[:56]
    print(f"디스크 {desc['number']}   {model}   {desc['size']:,} B   {letter}   {desc['serial'][:12]}")
    print(f"FAT32   시작 {desc['fat']['hidden']:,} 섹터   클러스터 {desc['fat']['clusters']:,}개   부트 사본 일치")
    if cmd=='detect':
        return
    meta=system(root,empty=stage=='G1' and cmd=='issue')
    uid=dict(desc,system=meta)
    def guard():
        if disk(letter)!=desc:
            raise ValueError('장치 교체 감지')
    if cmd=='issue':
        if not sys.stdin.isatty():
            raise ValueError('전용 매체 발급은 로컬 대화형 콘솔만 허용')
        print('진단 전용 매체에 한 단계만 준비합니다. 이전 발급분이 있으면 이중 보관본과 같은 파일만 교체합니다.')
        print('설치·복구 매체와 기존 Gate 0은 사용할 수 없습니다. 새 매체는 별도 승인 후 사용하세요.')
        word='발급 '+stage+' '+desc['serial'][:12]
        if input('승인된 경우에만 다음 문구를 입력하세요. '+word+'\n')!=word:
            raise ValueError('발급 취소')
    report=action(job,stage,uid,root,cmd,guard)
    if report:
        files,confirmed=checked_evidence(job,stage)
        print(describe(confirmed,files.get(LOG)))
    else:
        print({'issue':'기록 완료. 안전 제거 후 다시 연결하고 2번 대조를 하세요.',
               'check':'발급본 대조 완료. 차량 실행은 별도 절차를 확인하세요.',
               'A':'첫 사본 보관. 안전 제거·재연결 뒤 4번으로 독립 재독하세요.'}[cmd])


def main():
    if not __debug__ or sys.platform!='win32':
        raise RuntimeError('Windows 개발 PC 필요')
    print('OASIS 87    현장 PC 도구    차량 설치 · DSP · 원격 실행 보류')
    print('G1 순정 → SW 영상 → AAC 음향 → G2 설치 후 → G3 복원 전 → G4 순정 복귀')
    print('독립 설치용 I · 복구용 R은 이 도구의 쓰기 대상이 아닙니다.')
    if not verify('Field86ready'):
        raise ValueError('점검표 원본 확인 필요')
    for code in ('G1','SW','AAC'):
        files,_=kit(code)
        print(code,len(files),'개 원본 일치')
    print('0 종료   1 발급   2 발급본 대조   3 첫 수집   4 재수집·분석')
    print('5 보관본 분석   6 점검표 종합   7 전체 이력   8 장치 식별   9 별도 시각·화면 기록')
    choice=input('작업 번호  ').lstrip('\ufeff').strip()
    if choice=='0':
        return
    cmd=ACTIONS[choice]
    name=input('현장 기록 번호 (영문·숫자 3~20자)  ').strip()
    if not re.fullmatch('[A-Za-z0-9]{3,20}',name):
        raise ValueError('기록 번호 오류')
    stage='G1' if cmd in ('chain','detect') else input('단계  ').strip().upper()
    if stage not in STAGES:
        raise ValueError('단계 오류')
    folder=_local(ROOT)/('Visit'+name)
    if cmd=='issue' and stage=='G1' and not folder.exists():
        folder.mkdir()
    if cmd!='detect':
        _local(folder)
        print('고정 디스크 보관 위치',folder)
    task(folder,cmd,stage)


if __name__=='__main__':
    try:
        main()
    except (ValueError,RuntimeError,OSError,EOFError,ArithmeticError,LookupError,AssertionError,
            TypeError,subprocess.SubprocessError) as error:
        print('중단  매체를 사용하거나 덮어쓰지 마세요. 원본·현장 기록을 보존하세요.',file=sys.stderr)
        if isinstance(error,ValueError) and re.fullmatch('[가-힣 ·~A-Za-z0-9]+',str(error)):
            print(str(error),file=sys.stderr)
        sys.exit(1)
