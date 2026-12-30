"""Offline .061 vehicle/audio inventory. No device, DLL loading or guest execution."""
from check96_vehicle import (INDEX, SCOPE, OEM, OFFICIAL, app_files, load,
                             sha256, capstone, pefile, csv, json, re, Counter)

SOUND=('GetAVCSpeed','GetAVCSpeedStep','GetBeepMode','GetBeepValue')
LIBS={'LibSound.dll':('lSound',SOUND+('Beep','GetSoundAuthority','GetBalanceValue',
                                     'GetFaderValue','HandleReceivedProtocol')),
      'LibCubis.dll':('lCubis',('GetDriveInfo','GetEcoDriveInfo','GetTotDriveDistance',
                                'GetEngineType','GetTransType'))}
WAVE='NK/module/saf7730wav.dll'
AV='DiskA/Application/Av/'
LIGHTS=re.compile(r'\bBCM\b|turn[ ._-]?(?:lamp|light|sig|sw|fl|left|right)|'
                  r'(?:lh|rh|left|right|dir|emerg|haz)[ ._-]?(?:indicat|flash|blink|wink|lamp|ltg|signal)|'
                  r'emergency.?light|hazard|flasher|flsh|indicat(?:or|ion).?(?:rh|lh|turn)|telltale|'
                  r'blinker|wink(?:er|ing)?(?:left|right)|multi.?funct(?:ion)?.?sw|flash(?:er)?.?lamp|'
                  r'차선변경|비상[ ._-]?(?:경고|점멸|깜|등)|방향[ ._-]?(?:등|지시)|방향표시등',re.I)


def review():
    if not __debug__:
        raise ValueError('verification required')
    mods=json.loads((INDEX/'symbols.json').read_bytes())['modules']
    inventory={r['path']:r['sha256'] for r in csv.DictReader(
        SCOPE.read_text(encoding='utf8').splitlines(),delimiter='\t')}
    assert len(mods)==399 and all(m['sha256']==inventory[k] for k,m in mods.items())
    used={}
    for lib,(prefix,keys) in LIBS.items():
        for key in keys:
            name=prefix+key
            ordinal,=[i for i,(_,n) in mods[AV+lib]['exports'].items() if n==name]
            used[name]=sorted(p for p,m in mods.items() if any(
                dll.lower()==lib.lower() and str(sym) in (ordinal,name)
                for dll,sym in m['imports'].values()))
    assert all(AV+'GDdmedia.exe' in v for k,v in used.items() if k.startswith('lSound'))
    assert not any(v for k,v in used.items() if k.startswith('lCubis'))
    markers=Counter()
    hits=Counter()
    count=Counter()
    with (INDEX/'strings.jsonl').open('rb') as stream:
        for row in stream:
            path,_,_,s=json.loads(row)
            count[path]+=1
            if path==WAVE and s in ('Audio Mixer','Not Supported Format: Channels=%d','Master Volume'):
                markers[s]+=1
            if LIGHTS.search(s):
                hits[path]+=1
    assert sum(count.values())==941310 and all(count[k]==v['strings'] for k,v in mods.items())
    assert len(markers)==3 and all(v==1 for v in markers.values())
    pair=load(OEM/'GD13MY')
    assert tuple(sha256(b).hexdigest() for b in pair)==OFFICIAL
    data,=[blob for path,blob in app_files(*pair) if path=='/Application/Av/LibSound.dll']
    assert sha256(data).hexdigest()==inventory[AV+'LibSound.dll']
    arm=capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_ARM)
    cached=[]
    with pefile.PE(data=data,fast_load=True) as pe:
        pe.parse_data_directories([0])
        for sym in pe.DIRECTORY_ENTRY_EXPORT.symbols:
            if not sym.name or sym.name.decode() not in {'lSound'+s for s in SOUND}:
                continue
            ops=list(arm.disasm(pe.get_data(sym.address,12),sym.address))
            assert [op.mnemonic for op in ops]==['ldr','ldr','mov']
            assert ops[0].op_str=='r3, [pc, #4]' and ops[1].op_str.startswith('r0, [r3, #')
            assert ops[2].op_str=='pc, lr'
            cached.append(sym.name.decode())
    assert len(cached)==len(SOUND)
    return dict(physical=False,stock_execution=False,imports=used,cached=sorted(cached),
                wave_labels=markers,extra_turn_candidates=hits)


if __name__=='__main__':
    print(json.dumps(review(),indent=2,sort_keys=True))
