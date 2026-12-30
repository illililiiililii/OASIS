"""Read-only .061 inventory review. No device APIs or execution of vehicle code."""
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import re

import capstone
import pefile
from av10_keep import OFFICIAL, OEM, app_files, load

REPO=Path(__file__).resolve().parents[1]
INDEX=REPO.parent/'Workspace/stock-accel'
SCOPE=REPO/'docs/research/gd13my-hardware-acceleration/inventory.tsv'
GETTERS=('GetCANVersion','GetAltLState','GetIGNState','GetIlluminate','GetRearViewState')
SYSTEM=GETTERS+('GetDriveState','RequestCANVersion','RequestCarInfo','HandleReceivedProtocol')
DATC=('GetOutSideTemp','GetDrTemp','GetPsTemp','GetTempUnit','GetBlower','GetDualDisp',
      'GetAcDisp','IsAutoDefogBlink','GetMonitorData','HandleReceivedProtocol')
TURN=re.compile(r'(?:turn|direction)[ _./-]?(?:sig|lamp|indicat|light|switch)|'
                r'(?:left|right|side|lh|rh)[ _./-]?(?:signal|lamp|blink|flasher)|'
                r'(?:signal|lamp|blink|flasher)[ _./-]?(?:left|right|lh|rh)|'
                r'hazard|blinker|winker|turnind|t[/_-]sig|indlamp|emergency[ _-]?flasher',re.I)
CAN=re.compile(r'(?:^|[^a-z0-9])(?:[mbc]-?can|canbus|can\d?:|can\d?\.dll|can[_-](?:init|open|read|rx|tx|bus|driver)|'
               r'can[ _-]?(?:controller|transceiver|message|frame|msg|channel|driver|bus))(?![a-z])',re.I)
KOREAN=('방향지시','방향 지시','깜빡이','깜박이','비상등','비상 경고등','비상점멸','좌측 방향등','우측 방향등')
KOR=re.compile(b'|'.join(re.escape(t.encode(enc)) for t in KOREAN for enc in ('utf-16le','cp949')))


def run():
    if not __debug__:
        raise ValueError('inventory verification required')
    mods=json.loads((INDEX/'symbols.json').read_bytes())['modules']
    entries={r['path']:r for r in csv.DictReader(SCOPE.read_text(encoding='utf8').splitlines(),delimiter='\t')}
    assert len(mods)==399 and all(v['sha256']==entries[k]['sha256'] for k,v in mods.items())
    apis={}
    for lib,keys,prefix in (('LibSystem.dll',SYSTEM,'lSystem'),('LibDATC.dll',DATC,'lDATC')):
        record=mods['DiskA/Application/Av/'+lib]
        for key in keys:
            fn=prefix+key
            ordinal,=[n for n,(_,a) in record['exports'].items() if a==fn]
            # Count syntactic A32 import references, never runtime invocations.
            used={}
            for path,m in mods.items():
                slots={int(r) for r,(dll,api) in m['imports'].items()
                       if dll.lower()==lib.lower() and str(api) in (fn,ordinal)}
                if slots:
                    used[Path(path).name]=sum(x in slots for x in m['thunks'].values())
            apis[fn]=used
    assert not any(apis['lSystem'+key] for key in ('GetCANVersion','RequestCANVersion','RequestCarInfo'))
    assert all('GDdmedia.exe' in apis[k] for k in ('lDATCHandleReceivedProtocol','lSystemHandleReceivedProtocol',
                                                   'lSystemGetDriveState','lSystemGetRearViewState','lSystemGetIlluminate'))
    counts=Counter()
    hints=Counter()
    for path,m in mods.items():
        symbols=[Path(path).name]+[a for _,a in m['exports'].values() if a]
        symbols.extend(str(a) for _,a in m['imports'].values())
        for text in symbols:
            if CAN.search(text):hints['CAN symbol '+path]+=1
            if TURN.search(text):hints['turn symbol '+path]+=1
    with (INDEX/'strings.jsonl').open('rb') as f:
        for raw in f:
            path,_,_,text=json.loads(raw)
            counts[path]+=1
            if TURN.search(text):hints['turn text '+path]+=1
            if CAN.search(text):hints['CAN text '+path]+=1
            if 'blink' in text.lower():hints['blink '+path]+=1
            if 'Gear Status' in text or 'Tacho Status' in text:hints['GPS diagnostic labels '+path]+=1
            if 'AN_SYS_CARINFO' in text:hints['navigation car info '+path]+=1
    assert sum(counts.values())==941310 and all(counts[k]==m['strings'] for k,m in mods.items())
    pair=load(OEM/'GD13MY')
    assert tuple(sha256(x).hexdigest() for x in pair)==OFFICIAL
    seen=set()
    direct=[]
    for path,data in app_files(*pair):
        key='DiskA'+path
        assert key not in seen and sha256(data).hexdigest()==mods[key]['sha256']
        seen.add(key)
        if KOR.search(data):hints['Korean turn bytes '+key]+=1
        if path.endswith('/LibSystem.dll'):
            engine=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_ARM)
            with pefile.PE(data=data,fast_load=True) as pe:
                pe.parse_data_directories([0])
                for sym in pe.DIRECTORY_ENTRY_EXPORT.symbols:
                    if not sym.name or sym.name.decode() not in ['lSystem'+k for k in GETTERS]:continue
                    ins=list(engine.disasm(pe.get_data(sym.address,12),sym.address))
                    assert [i.mnemonic for i in ins]==['ldr','ldr','mov']
                    assert ins[0].op_str=='r3, [pc, #4]' and ins[1].op_str.startswith('r0, [r3, #')
                    assert ins[2].op_str=='pc, lr'
                    direct.append(sym.name.decode())
    assert len(seen)==119 and len(direct)==len(GETTERS)
    return dict(scope='GD13MY .061 local metadata and original DiskA',physical=False,executed_stock_code=False,
                indexed=len(mods),strings=sum(counts.values()),app_hashes=len(seen),
                cached_getters=sorted(direct),import_literal_candidates=apis,hints=dict(sorted(hints.items())))


if __name__=='__main__':
    print(json.dumps(run(),indent=2,ensure_ascii=False))
