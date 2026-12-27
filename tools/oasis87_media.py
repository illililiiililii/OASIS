"""Sequential diagnostics. No formatting, updates, launcher, install or recovery payload."""
import json
import os
from datetime import datetime, timedelta
from hashlib import sha256
from pathlib import Path
import re
import shutil
import subprocess

from oasis61_field import _local, _regular, _read, LOG
from oasis77_field import TARGET, WORK, check
from oasis85_field import SVI, checked
from oasis86_bench import references, FILES, review
from oasis86_visit import inventory_snapshot, clock, clock_stamp
from gates44_media import validate_pins
from oasis87_fat import inspect_volume

STAGES={'G1':'install-pre','SW':'SW','AAC':'AAC','G2':'install-post',
        'G3':'return-pre','G4':'return-post'}
GATE85='7283332bf2962687abbf5622072b2afc2400d0cff0275e942cec7d2c8777e6cd'
ROOT=WORK/'astra87'
DIR='OASIS43'


def digest(data):
    return sha256(data).hexdigest()


def identify(row):
    serial=row['serial'].strip().upper()
    identity=digest(serial.encode('utf8'))
    if (len(serial)<5 or len(set(serial))<2 or identity==GATE85 or not row['model']
            or not re.fullmatch(r'\\\\\?\\Volume\{[A-Za-z0-9-]{36}\}\\',row['volume'])
            or not re.fullmatch('[D-Z]',row['letter']) or row['number']<0
            or row['offset']+row['length']>row['size'] or row['length']<256<<20):
        raise ValueError('매체 식별 실패 또는 보존 대상')
    return dict(row,serial=identity)


def inventory(letter):
    if os.name!='nt' or not re.fullmatch('[D-Z]',letter):
        raise ValueError('진단 전용 USB 문자 필요')
    ps=Path(os.environ.get('OASIS87_PWSH',''))
    if not ps.is_absolute() or ps.name.lower()!='pwsh.exe' or not ps.is_file():
        raise ValueError('현장 도구 전용 콘솔 필요')
    data=subprocess.run([str(ps),'-NoProfile','-NonInteractive','-File',
                         str(Path(__file__).with_name('Get-OASIS87Disk.ps1')),letter],
                        check=True,capture_output=True,timeout=40).stdout
    result=identify(json.loads(data.decode('utf-8-sig')))
    if result['letter']!=letter:
        raise ValueError('드라이브 불일치')
    return result


def disk(letter):
    unit=inventory(letter)
    geometry=inspect_volume(unit)
    if unit!=inventory(letter):
        raise ValueError('볼륨 확인 중 장치 변경')
    return dict(unit,fat=geometry)


def kit(stage):
    profile=STAGES[stage]
    if stage.startswith('G'):
        source=_local(TARGET/'Gate0'/'USB')
        pins=check(source,'Gate0')['files']
        log=LOG
    else:
        source=_local(TARGET/'SW'/'USB' if profile=='SW' else WORK/'astra86/aac86a/USB')
        pins=references(profile)
        validate_pins(source,pins)
        log=FILES[profile]
    blobs={f.name:f.read_bytes() for f in (source/DIR).iterdir()}
    if {DIR.lower()+'/'+n.lower():digest(v) for n,v in blobs.items()}!=pins or log not in blobs:
        raise ValueError('원본 키트 대조 실패')
    return blobs,log


def read_one(path):
    m=checked(path,False)
    with path.open('rb') as f:
        data=f.read((4<<20)+1)
        if not data or len(data)!=m.st_size or not os.path.samestat(m,os.fstat(f.fileno())):
            raise ValueError('매체 변경 또는 짧은 읽기')
    return data


def tree(root,names):
    checked(root,True)
    if {p.name for p in root.iterdir()}!=set(names):
        raise ValueError('허용 목록 외 파일 또는 누락')
    return {n:read_one(root/n) for n in names}


def system(root,empty=False):
    checked(root,True)
    found={p.name for p in root.iterdir()}
    if found-{SVI}!=(set() if empty else {DIR}):
        raise ValueError('전용 매체 이외의 내용 발견')
    if SVI not in found:
        return {}
    folder=root/SVI
    if getattr(checked(folder,True),'st_file_attributes',0)&6!=6:
        raise ValueError('Windows 메타데이터 속성')
    part=tree(folder,('WPSettings.dat','IndexerVolumeGuid'))
    if (len(part['WPSettings.dat'])!=12 or part['WPSettings.dat'][:4]!=b'\x0c\0\0\0'
            or len(part['IndexerVolumeGuid'])!=76 or not re.fullmatch(
                r'\{[0-9A-Fa-f]{8}-(?:[0-9A-Fa-f]{4}-){3}[0-9A-Fa-f]{12}\}',
                part['IndexerVolumeGuid'].decode('utf-16-le'))):
        raise ValueError('Windows 메타데이터 형식')
    return {k:digest(v) for k,v in part.items()}


def write_new(path,raw):
    if not raw:
        raise ValueError('빈 기록')
    with path.open('xb') as f:
        if f.write(raw)!=len(raw):
            raise OSError('불완전한 쓰기')
        f.flush()
        os.fsync(f.fileno())
    if read_one(path)!=raw:
        raise OSError('재독 불일치')


def snapshot(folder,stage,used=True):
    ref,log=kit(stage)
    actual=tree(folder/DIR,ref)
    if used:
        content=actual[log]
        if ref[log]==content or len(content)>(1<<20 if log==LOG else 2_000_000):
            raise ValueError('미사용 티켓 또는 비정상 기록')
        ref[log]=content
    if ref!=actual:
        raise ValueError('진단 키트 해시 불일치')
    return actual


def store(folder,files,guard=None):
    executables=[name for name in files if name.casefold().endswith('.exe')]
    if len(executables)!=1:
        raise ValueError('단일 진단 프로그램 필요')
    exe=executables[0]
    payload={n:v for n,v in files.items() if n!=exe}
    folder.mkdir()
    for name,raw in payload.items():
        write_new(folder/name,raw)
    # Re-check the disk, the root whitelist and all written inputs before
    # leaving an executable on a volume. A detached drive must stop here.
    if guard:
        guard(False)
    if tree(folder,payload)!=payload:
        raise ValueError('실행 파일 직전 내용 불일치')
    write_new(folder/exe,files[exe])


def evidence(job,stage):
    folder=_local(job/STAGES[stage])
    media=_local(job/(stage+'-media')) if stage.startswith('G') else folder
    a,b=(_local(media/n) for n in ('A','B'))
    if a.samefile(b):
        raise ValueError('별도 사본 필요')
    first=snapshot(a,stage)
    if first!=snapshot(b,stage):
        raise ValueError('독립 채취본 불일치')
    if stage.startswith('G'):
        raw=first[LOG]
        for n in ('A','B'):
            if _read(_local(folder/n)/LOG)!=raw:
                raise ValueError('게이트 증빙 변경')
        report,copy=inventory_snapshot(folder,STAGES[stage])
        if copy is not None and copy!=raw:
            raise ValueError('게이트 재검사 불일치')
    else:
        report=review(stage,folder)
        if not report['kit_files_verified'] or report['sha256']!=digest(first[FILES[stage]]):
            raise ValueError('벤치마크 재검사 불일치')
    return first,report


def capture(job,stage,root,letter):
    if letter not in ('A','B'):
        raise ValueError('사본 순서')
    files=snapshot(root,stage)
    path=job/STAGES[stage]
    media=job/(stage+'-media') if stage.startswith('G') else path
    if letter=='A':
        path.mkdir()
        if media!=path:
            media.mkdir()
    else:
        _local(path)
        if snapshot(_local(_local(media)/'A'),stage)!=files:
            raise ValueError('두 번째 매체 읽기 불일치')
    dest=media/letter
    dest.mkdir()
    store(dest/DIR,files)
    if stage.startswith('G'):
        (path/letter).mkdir()
        write_new(path/letter/LOG,files[LOG])
    if snapshot(dest,stage)!=files or snapshot(root,stage)!=files:
        raise ValueError('복사 중 변경')
    return evidence(job,stage)[1] if letter=='B' else None


def replace(root,old,files,guard):
    """Only self-issued files matching *both* archived copies. No recursive removal."""
    guard(not old)
    dst=root/DIR
    if old:
        if tree(dst,old)!=old:
            raise ValueError('교체 직전 불일치')
        for name in sorted(old,key=lambda n:not n.casefold().endswith('.exe')):
            checked(dst,True)
            p=dst/name
            if read_one(p)!=old[name]:
                raise ValueError('교체 중 변경')
            p.unlink()
        dst.rmdir()
        guard(True)
    store(dst,files,guard)
    if tree(dst,files)!=files:
        raise ValueError('발급 실패')



def seal(job,name,files):
    log=LOG if name.startswith('G') else FILES[name]
    return digest(_read(job/(name+'.issued'))+files[log]).encode('ascii')


def detail(raw):
    lines=[x for x in raw.decode('ascii').splitlines() if x.startswith('CLOCK ')]
    if len(lines)!=2:
        raise ValueError('UTC 기록 누락')
    pair=[]
    for line in lines:
        utc=clock_stamp(line)
        p=dict(t.split('=',1) for t in line.split()[1:])
        local=datetime(*(int(p['local_'+k]) for k in ('year','month','day','hour','minute')))
        kst=(utc+timedelta(hours=9)).replace(second=0,microsecond=0)
        bias=p.get('bias_minutes')
        if (not p['tick'].isascii() or not p['tick'].isdecimal() or int(p['tick'])>=2**32
                or (bias is not None and not re.fullmatch(r'-?[0-9]{1,6}',bias))):
            raise ValueError('시계 또는 시간대 필드 손상')
        pair.append(dict(utc=utc.isoformat(),local=local.isoformat(),tick=int(p['tick']),
                         bias=None if bias is None else int(bias),
                         korean_offset=local==kst and bias=='-540' and p.get('tz_id') in ('0','1')))
    return pair


def clock_evidence(raw):
    pair=detail(raw)
    first,last=clock(raw)
    # GetTickCount is a 32-bit counter. The CE clock may resolve to whole seconds.
    span=(pair[1]['tick']-pair[0]['tick'])&0xffffffff
    delta=(last-first)//timedelta(milliseconds=1)
    return pair,span,delta,(0<span<=600000 and abs(delta-span)<=1000 and (delta>0 or span<1000))


def observation(stage,raw,start):
    actual=datetime.strptime(start,'%Y-%m-%d %H:%M:%S')
    begin,_=clock(raw)
    pair,_,_,consistent=clock_evidence(raw)
    if not consistent:
        raise ValueError('본체 UTC 경과와 진단 타이머 불일치')
    if abs((actual-begin).total_seconds())>60 or not all(s['korean_offset'] for s in pair):
        raise ValueError('본체 UTC 또는 한국 시간대 확인 필요')
    return dict(stage=stage,sha256=digest(raw),model='GD13MY.KOR.SOP.00.061',
                operator_observed=['visible_800x480','both_edges','correct_touch','utc_retained'],
                reference_utc=start)


def observed(folder,phase):
    kw={}
    if folder.parent.name.startswith('A010-'):
        from oasis88_field import edition_for
        kw['edition']=edition_for(folder.parent)
    item,raw=inventory_snapshot(folder,phase,**kw)
    if raw is None or 'verified' not in item:
        return item,raw
    # Keep the original geometry flag on the Gate report. A separately
    # recorded observation can resolve *only* the known stock stride case.
    stage=next(k for k,v in STAGES.items() if v==phase)
    sheet=folder.parent/(stage+'.panel')
    if not sheet.is_file():
        item.setdefault('blockers',[]).append('external_clock_panel_required')
        return item,raw
    proof=json.loads(_read(sheet))
    if proof!=observation(stage,raw,proof['reference_utc']):
        raise ValueError('독립 시각 화면 자료 불일치')
    item['operator']=proof
    if (item.get('blockers')==['screen_unconfirmed']
            and item['gate']['screen']==dict(width=1600,height=480)):
        item.pop('blockers')
    return item,raw


def history(job,stage):
    prior=list(STAGES)[:list(STAGES).index(stage)]
    previous=None
    seen=set()
    end=None
    for name in prior:
        previous,item=evidence(job,name)
        if _read(job/(name+'.sealed'))!=seal(job,name,previous):
            raise ValueError('기록 봉인 불일치')
        if name.startswith('G'):
            raw=previous[LOG]
            item,pair=observed(job/STAGES[name],STAGES[name])
            if pair!=raw:
                raise ValueError('대조 중 변경')
            # Stop before replacing even valid evidence if the updater or APP state is unclear.
            if 'verified' not in item or item.get('blockers'):
                raise ValueError('이전 순정 검사 중단 사유 확인 필요')
            begin,finish=clock(raw)
            if raw in seen or (end is not None and begin<=end):
                raise ValueError('기존 기록 재사용 또는 시각 역행')
            seen.add(raw)
            end=finish
    return previous


def receipt(job,stage,identity):
    files,_=kit(stage)
    return json.dumps(dict(stage=stage,unit=identity,kit={k:digest(v) for k,v in files.items()}),
                      sort_keys=True).encode('ascii')


def action(job,stage,identity,root,cmd,recheck):
    if not __debug__ or stage not in STAGES:
        raise ValueError('개발 PC와 올바른 단계 필요')
    job=_local(job)
    if shutil.disk_usage(job).free<128<<20:
        raise ValueError('PC 기록 공간 부족')
    stages=list(STAGES)
    ix=stages.index(stage)
    issued=ix if cmd=='issue' else ix+1
    for n,code in enumerate(stages):
        p=job/(code+'.issued')
        if n<issued:
            if _read(p)!=receipt(job,code,identity):
                raise ValueError('장치 또는 이전 발급 내역 불일치')
        elif p.exists() or p.is_symlink():
            raise ValueError('이미 발급한 단계 또는 순서 오류')
    meta=system(root,empty=issued==0)
    if meta!=identity['system']:
        raise ValueError('Windows 파일 변동')
    if cmd=='issue':
        previous=history(job,stage)
        if previous is not None and snapshot(root,stages[ix-1])!=previous:
            raise ValueError('직전 매체와 증빙 불일치')
        files,_=kit(stage)
        record=receipt(job,stage,identity)
        def unchanged(empty):
            recheck()
            if system(root,empty=empty)!=meta:
                raise ValueError('발급하기 전에 매체 변경')
        # Exclusive claim on the PC before the first media write. A partial job
        # remains blocked for inspection rather than restarting automatically.
        write_new(job/(stage+'.pending'),record)
        replace(root,previous,files,unchanged)
        if snapshot(root,stage,False)!=files or system(root)!=meta:
            raise ValueError('발급 재검사 오류')
        recheck()
        write_new(job/(stage+'.issued'),record)
        return
    if cmd=='check':
        snapshot(root,stage,False)
        recheck()
        write_new(job/(stage+'.checked'),receipt(job,stage,identity))
        return
    if cmd not in ('A','B') or _read(job/(stage+'.checked'))!=receipt(job,stage,identity):
        raise ValueError('발급 후 독립 대조 누락')
    captured=snapshot(root,stage)
    stamp=seal(job,stage,captured)
    if cmd=='B' and _read(job/(stage+'.first'))!=stamp:
        raise ValueError('첫 번째 기록과 두 번째 기록 불일치')
    value=capture(job,stage,root,cmd)
    recheck()
    if system(root)!=meta or snapshot(root,stage)!=captured:
        raise ValueError('수집 중 매체 변경')
    write_new(job/(stage+('.first' if cmd=='A' else '.sealed')),stamp)
    return value
