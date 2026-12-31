"""Add a single PC-only R13 evidence snapshot to the existing HOLD set. No installer writes."""
from hashlib import sha256
import io
import json
import os
import shutil
import sys
from PIL import Image

from check_a011_hold_results import DOC,ROOT,read,prepare
from check_a011_hold_inventory import described,inspect_tree,summary
from check_a011_reserve import NAMES,DEST,authorized,write_new,CHECKSUMS
from check_a011_wim import _local,unique_size

ROLE=NAMES[8]
SNAPSHOT='R13-HOLD'
BASE='c8d8b0cf5584cfd32d8fe219285a3de4c8bf562727f7f2075730b8c80d8a2113'
PINS={'aa-paint2228':'8dfa5552a6b402b167802e5ce0911754b712293ab6bab3be7cd0b93ed867b5a8',
      'earlier-copy20':'a23dd47194e40e2ff109bb9e7aed1895350e0061d5a9a4e8b97d573b5c7dd786',
      'earlier-undo':'8ad6db95287df0d82a4450ef850221e736ddd4c32cbb57b21824ac75d82917e7',
      'earlier-undo-copy20':'579b0afa961df5ad4306746a6dab2ae6efec35117218f884eb82df25b041b044'}
NOTE="""# A011-R13 가상 시험 기록 · 설치 승인 보류

정상 메뉴로 두 차례 설치·복원하고 순정 APP 119개를 대조한 기록이다.
두 번째 설치 후 최초 콜드 관측은 거부됐다. 이후 같은 설치본에서 다시 확인했다.
완료 표식 삭제나 특정 쓰기 횟수만으로 전원을 끄면 안 된다.
순정 관리자가 기동하지 않을 때 사용할 독립 복구 수단은 확보되지 않았다.

후방 안전 기준을 통과하지 못했다. 26M 입력에서 순정 2.480초에 비해
첫 복원은 3.849초, 두 번째 복원은 6.417초가 걸렸다. 20M 입력에서는
개선형의 네 번째 영상과 첫 복원본의 스무 번째 영상에서 가이드선이 빠졌다.
20M 첫 복원본 전경은 3.857초에 완성되어 같은 조건의 순정보다 1.312초 늦었다.
settled-only 폴더의 PNG는 화면이 완성된 이후다. 최초 전경 검사는
evidence 안의 각 첫 8쌍 판정과 틱 기록을 확인한다. 시간 단위는 32768 Hz다.

가상 AA 2227과 2228 모두 첫 영상에서 경고문과 가이드선이 누락됐다.
같은 세션으로 복귀했다는 사실만으로 후방 검사를 통과할 수 없다.
실제 스마트폰 연결, 스피커, 차체 및 물리 DSP 승인 근거로 사용하지 않는다.

이 묶음은 시험 증거의 일부다. 설치·복원 파일이나 인증 자료를 포함하지 않는다.
기존 결과 JSON은 UTF-8 LF, 가상 CE 화면은 원본 바이트 그대로 보관한다.
""".encode('utf8')


def document(name,pin):
    raw=read(DOC/('a011-r13-'+name+'.json')).replace(b'\r\n',b'\n')
    if sha256(raw).hexdigest()!=pin:raise ValueError('unexpected evidence '+name)
    return raw


def bind(files,receipts,record):
    sizes={k:list(described(v)) for k,v in files.items()}
    if (record['files']!=sizes or len(files)!=33 or record['cold_receipts']!=receipts or
            sha256(summary(sizes)).hexdigest()!=record['manifest_sha256'] or
            record['complete'] is not False or record['release'] is not False):
        raise ValueError('wrong snapshot members')


def plan():
    if not __debug__:raise ValueError('checked snapshot only')
    files,receipts=prepare()
    record=document('hold-subset',BASE)
    bind(files,receipts,json.loads(record))
    files['a011-r13-hold-subset.json']=record
    for key,pin in PINS.items():
        files['evidence/a011-r13-'+key+'.json']=document(key,pin)
    undo=json.loads(files['evidence/a011-r13-earlier-undo.json'])
    key='EarlierR13Undo20'
    assert undo['events']['key']==key and undo['release'] is False
    windows=json.loads(files['evidence/a011-r13-earlier-copy20.json'])
    windows.extend(json.loads(files['evidence/a011-r13-earlier-undo-copy20.json']))
    assert len(windows)==3
    for name,details in zip(('stock','enhanced','undo'),windows,strict=True):
        raw=files['evidence/a011-r13-earlier-'+name+'.json']
        events=json.loads(raw)['events']
        assert sha256(raw).hexdigest()==details['report'] and details['release'] is False
        assert events['key']==details['key'] and events['first8']==details['copy']['verdict']
    trace=json.loads(files['evidence/a011-r13-aa-paint2228.json'])
    assert trace['prior']==json.loads(files['evidence/a011-r13-aa-rear2227-rejected.json'])['hashes']
    assert trace['route']['returned'] is False and trace['release'] is False
    frame=read(ROOT/('rear96'+key)/('compare89sync'+key)/'camera.png')
    assert sha256(frame).hexdigest()==undo['observation']['screens']['camera']
    with Image.open(io.BytesIO(frame)) as img:
        assert img.format=='PNG' and img.size==(800,480)
        img.verify()
    files['settled-only/'+key+'.png']=frame
    files['HOLD.md']=NOTE
    files[CHECKSUMS]=summary({k:described(v) for k,v in files.items()})
    assert len(files)==41 and sum(map(len,files.values()))<4*1024**2
    return files


def specs(files):
    return {ROLE+'/'+SNAPSHOT+'/'+key:described(data) for key,data in files.items()}


def run(action):
    if (not __debug__ or os.name!='nt' or action not in ('--stage','--verify') or
            not authorized(DEST.parent)):
        raise ValueError('fixed local HOLD snapshot only')
    dest=_local(DEST/ROLE)
    files=plan()
    required=specs(files)
    if action=='--stage':
        inspect_tree(dest,{})
        available=shutil.disk_usage(dest).free
        # Keep the projected installer copies and single-instance archive in reserve.
        if available<(16<<30)+5257229475+2670547718+(32<<20)+2*unique_size(required):
            raise ValueError('insufficient headroom')
        target=dest/SNAPSHOT
        target.mkdir()
        _local(target)
        for key,data in files.items():write_new(target,key,data)
    inspect_tree(dest,{k.removeprefix(ROLE+'/'):v for k,v in required.items()})
    return dict(version='A011-R13',physical=False,release=False,complete=False,
                role=9,files=len(files),bytes=sum(map(len,files.values())),
                listing=sha256(files[CHECKSUMS]).hexdigest(),folder=SNAPSHOT)


if __name__=='__main__':print(json.dumps(run(*sys.argv[1:]),indent=2))
