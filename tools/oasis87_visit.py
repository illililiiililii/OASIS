"""Korean PC console for a separate diagnostic disk. Installation is never authorized here."""
import json
from hashlib import file_digest
from pathlib import Path
import re
import subprocess
import sys
from oasis86_brief import brief
from oasis86_visit import _assess,_chain,template,observations
from oasis86_sheet import PAGES,LABELS
from oasis86_offline import verify
from oasis86_recovery import packages
from oasis61_field import _regular
from gates47_results import inventory
from oasis87_media import STAGES,ROOT,LOG,action,disk,evidence,kit,system,_local,seal,_read,observed,clock_evidence,observation,write_new

ACTIONS={'1':'issue','2':'check','3':'A','4':'B','5':'review','6':'form','7':'chain','8':'detect','9':'panel',
         '10':'worksheet','11':'progress'}


def describe(report,raw=None):
    lines=[brief(report)]
    if raw is not None and 'gate' in report and 'verified' not in report:
        try:
            listed=inventory(raw.decode('ascii').splitlines())
        except (ValueError,UnicodeError):
            listed={}
        if '/application/ucomh_new.up' in listed:
            lines.append('중단  이전 관리자 사본 UComH_New.up 잔존. install.a가 없어도 완료로 보지 마세요.')
            manager=listed.get('/application/ucomh_new.exe')
            if not manager or not manager['bytes']:
                lines.append('관리자 EXE 누락 또는 0바이트. .up이 유일한 사본일 수 있습니다.')
                lines.append('일반 업데이트를 재시도하면 기존 백업이 먼저 삭제될 수 있습니다. 재설치 금지.')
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


def worksheet(job,stage):
    if not stage.startswith('G'):
        raise ValueError('단계별 Gate 기록 필요')
    phase=STAGES[stage]
    path=job/(phase+'.json')
    if path.exists() or path.is_symlink():
        raise ValueError('기존 점검표 보존')
    files,_=checked_evidence(job,stage)
    form=template(phase)
    print(stage,PAGES[phase],'직접 관찰만 기록 · 설치 보류')
    print('한 번 저장하면 이 도구로 변경할 수 없습니다. 중간 취소는 Q입니다.')
    model=input('순정 버전 전체 입력  ').strip()
    if model!='GD13MY.KOR.SOP.00.061':
        raise ValueError('순정 버전 불일치 또는 미확인')
    form['model']=model
    seen=form['observations']
    print('1 정상    2 이상    Enter 미확인    Q 취소')
    for i,key in enumerate(seen,1):
        value=input(f'{i:02d}/{len(seen)}  {LABELS[key]}  ').strip()
        if value not in ('1','2',''):
            print('기록 취소. 기존 증빙은 유지했습니다.')
            return
        seen[key]={'1':'PASS','2':'FAIL','':'UNKNOWN'}[value]
    stops=[k for k in seen if seen[k]!='PASS']
    for k in stops:
        print('이상' if seen[k]=='FAIL' else '미확인',LABELS[k])
    print('정상',len(seen)-len(stops),'중단 사유',len(stops))
    if input('관찰값을 보관하려면 기록저장 입력  ')!='기록저장':
        print('기록 취소')
        return
    if checked_evidence(job,stage)[0]!=files:
        raise ValueError('입력 중 증빙 변경')
    write_new(path,json.dumps(form,ensure_ascii=False,indent=2).encode('utf-8'))
    if len(observations(path,phase))!=len(stops):
        raise ValueError('저장한 점검표 대조 필요')
    print('PC 기록 저장. 미확인 또는 이상 항목이 하나라도 있으면 중단하세요.')


def progress(job):
    # Read only. A seal records two matching samples, not a safe installation.
    print('기록 현황 · 승인이나 합격 판정은 11번에서 제공하지 않습니다.')
    for stage,phase in STAGES.items():
        flags=[job/(stage+'.'+s) for s in ('pending','issued','checked','first','sealed')]
        exists=[p.exists() or p.is_symlink() for p in flags]
        depth=sum(exists)
        if exists!=sorted(exists,reverse=True):
            raise ValueError('단계 기록 일부 누락')
        if depth<5:
            print(stage,('미발급','발급 도중 중단 · 덮어쓰기 금지','발급 후 별도 대조 대기',
                         '발급본 대조 기록 있음 · 결과 미수집','첫 수집만 기록 · 재연결 후 재독 필요')[depth])
            break
        files,_=checked_evidence(job,stage)
        print(stage,'보관본 두 개와 원본 목록 대조 일치')
        if stage.startswith('G'):
            item,raw=observed(job/phase,phase)
            if raw is not None and raw!=files[LOG]:
                raise ValueError('보관본 변경')
            if item.get('blockers') or 'verified' not in item:
                print(describe(item,raw))
            if 'external_clock_panel_required' in item.get('blockers',[]):
                print('시각·화면 독립 증빙 누락 · 9번')
            path=job/(phase+'.json')
            if path.is_file():
                print('점검표의 이상·미확인',len(observations(path,phase)))
            else:
                print('점검표 없음 · 10번')
    print('성능·중단 여부는 6번 단계 종합, 최종 복원 대조는 7번으로 확인하세요.')


def assessment(job,stage,bundles):
    phase=STAGES[stage]
    item,raw=observed(job/phase,phase)
    if raw!=bundles[stage][0][LOG]:
        raise ValueError('시점 대조 중 변경')
    perf=[job/'SW',job/'AAC'] if stage=='G1' else [None,None]
    return _assess(item,phase,job/(phase+'.json'),*perf),raw


def task(job,cmd,stage):
    if cmd=='worksheet':
        return worksheet(job,stage)
    if cmd=='progress':
        return progress(job)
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


def departure(edition=None):
    """Local sources only. Never inspect any attached USB in this mode."""
    manual=_local(ROOT)/'A5MS1CKR10.pdf'
    if _regular(manual).st_size!=72055334:
        raise ValueError('내수 설명서 확인 필요')
    with manual.open('rb') as reader:
        if file_digest(reader,'sha256').hexdigest()!='856947cf2d329ec492d0fcf827d37faff9c492160d44de316e35578357a56d53':
            raise ValueError('내수 설명서 원본 불일치')
    if edition is not None:
        from oasis88_field import departure88
        return departure88(edition,manual)
    result=packages()
    lines=[brief(result)]
    for key,label,count,rb in [('A009','I 설치',122,False),('retain118','R 보존형',118,False),
                               ('return119','R 전체 APP',119,True)]:
        item=result['packages'][key]
        if (item['archive_files']!=count or item['writes_rb'] is not rb or
                item['writes_manager'] is not True or item['installation']!='HOLD'):
            raise ValueError('후보 구성 재검토 필요')
        lines.append(f"{label}   APP {count}개   RBMedia "+('교체' if rb else '유지')+'   관리자 교체')
    lines.extend([f'내수 설명서 일치  {manual}', '전면 키 17·19쪽    RESET 주의 24~25쪽    기종 296~297쪽',
                  'D 진단용만 단계별 재사용   I·R 별도 보관   기존 Gate 0 보존',
                  '두 R은 순정 관리자가 필요합니다. 특수·비상 설치를 시도하지 마세요.',
                  '탈거 전 AVN센터에 Explorer 복귀와 APP·관리자 동시 장애 복구 수단을 확인하세요.',
                  '차량 작업은 계속 보류합니다.'])
    return '\n'.join(lines)


def main(edition=None):
    if not __debug__ or sys.platform!='win32':
        raise RuntimeError('Windows 개발 PC 필요')
    print('OASIS', '87' if edition is None else '88 A010 '+edition, '현장 PC 도구   차량 설치 · DSP · 원격 실행 보류')
    print('G1 순정 → SW 영상 → AAC 음향 → G2 설치 후 → G3 복원 전 → G4 순정 복귀')
    print('독립 설치용 I · 복구용 R은 이 도구의 쓰기 대상이 아닙니다.')
    if not verify('Field86ready'):
        raise ValueError('점검표 원본 확인 필요')
    for code in ('G1','SW','AAC'):
        files,_=kit(code)
        print(code,len(files),'개 원본 일치')
    print('0 종료   1 발급   2 발급본 대조   3 첫 수집   4 재수집·분석')
    print('5 보관본 분석   6 점검표 종합   7 전체 이력   8 장치 식별   9 별도 시각·화면 기록')
    print('10 현장 점검표 기록   11 PC 보관 현황   12 출발 전 PC 자료 대조')
    choice=input('작업 번호  ').lstrip('\ufeff').strip()
    if choice=='0':
        return
    if choice=='12':
        print('로컬 설명서 및 설치·복원 원본 전체를 대조합니다.')
        print(departure(edition))
        return
    cmd=ACTIONS[choice]
    name=input('현장 기록 번호 (영문·숫자 3~20자)  ').strip()
    if not re.fullmatch('[A-Za-z0-9]{3,20}',name):
        raise ValueError('기록 번호 오류')
    stage='G1' if cmd in ('chain','detect','progress') else input('단계  ').strip().upper()
    if stage not in STAGES:
        raise ValueError('단계 오류')
    if edition is None:
        folder=_local(ROOT)/('Visit'+name)
    else:
        from oasis88_field import visit88
        folder=visit88(edition,name)
    if cmd=='issue' and stage=='G1' and not folder.exists():
        folder.mkdir()
    if cmd!='detect':
        _local(folder)
        print('고정 디스크 보관 위치',folder)
    task(folder,cmd,stage)


if __name__=='__main__':
    try:
        import argparse
        parser=argparse.ArgumentParser()
        parser.add_argument('--a010',choices=('base','enhanced'))
        main(parser.parse_args().a010)
    except (ValueError,RuntimeError,OSError,EOFError,ArithmeticError,LookupError,AssertionError,
            TypeError,subprocess.SubprocessError) as error:
        print('중단  매체를 사용하거나 덮어쓰지 마세요. 원본·현장 기록을 보존하세요.',file=sys.stderr)
        if isinstance(error,ValueError) and re.fullmatch('[가-힣 ·~A-Za-z0-9]+',str(error)):
            print(str(error),file=sys.stderr)
        sys.exit(1)
