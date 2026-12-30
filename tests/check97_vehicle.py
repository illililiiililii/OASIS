"""Read-only .061 inventory. No DLL execution, device or vehicle interfaces."""
from check96_vehicle import INDEX, SCOPE, Counter, csv, json, re

AV = 'DiskA/Application/Av/'
CHECK = {
    'LibSystem.dll': ('lSystem', ('GetIGNState', 'GetAltLState', 'GetIlluminate', 'GetDriveState',
                               'GetRearViewState', 'GetTiltAngle', 'HandleReceivedTiltProtocol')),
    'LibPGS.dll': ('lPgs', ('GetGuideState', 'GetState', 'GetViewScreen', 'HandleReceivedProtocol', 'Init')),
    'LibDATC.dll': ('lDATC', ('GetOutSideTemp', 'GetDrTemp', 'GetPsTemp', 'GetBlower',
                                'GetIntakeDisp', 'GetAcDisp', 'HandleReceivedProtocol')),
}
TERMS = re.compile(
    r'\b(?:ACC|IGN(?:ITION)?)[ _-]?(?:ON|OFF|STATE)|\b(?:SPAS|RPAS|FPAS|TPMS|MDPS)\b|'
    r'SASAngle|Steer(?:ing)?.?(?:Angle|Whl|wheel)|Park(?:ing)?.?(?:Assist|Sensor|distance)|'
    r'(?:door|trunk|tailgate|bonnet|hood).?(?:sw|open|stat|ajar)|head.?lamp|high.?beam|low.?beam|'
    r'(?:fuel|coolant|batt(?:ery)?).?(?:level|amount|temp|volt)|조향각|트렁크|미등|전조등|주차.?보조|'
    r'시동.?상태|방향지시등|도어.?열|MssgCarIllumi (?:On|Off)|SetIllumination Map color (?:mode auto|Night|Day)|'
    r'\[MICOM->SYSTEM\] Illuminate Message', re.I)


def audit():
    if not __debug__:
        raise ValueError('verification required')
    mods = json.loads((INDEX/'symbols.json').read_bytes())['modules']
    pins = {r['path']:r['sha256'] for r in csv.DictReader(
        SCOPE.read_text(encoding='utf8').splitlines(), delimiter='\t')}
    assert len(mods) == 399 and all(row['sha256'] == pins[p] for p,row in mods.items())
    uses = {}
    for lib,(prefix,keys) in CHECK.items():
        for key in keys:
            name = prefix+key
            ordinal, = [o for o,(_,s) in mods[AV+lib]['exports'].items() if s == name]
            uses[name] = sorted(p for p,row in mods.items() if any(
                dll.lower() == lib.lower() and str(sym) in (ordinal,name)
                for dll,sym in row['imports'].values()))
    assert not any(v for k,v in uses.items() if k.startswith('lPgs'))
    for name in ('lSystemGetIlluminate','lSystemGetRearViewState','lDATCHandleReceivedProtocol'):
        assert AV+'GDdmedia.exe' in uses[name]
    counts, hits, evidence = Counter(), Counter(), set()
    with (INDEX/'strings.jsonl').open('rb') as stream:
        for line in stream:
            p,_,_,s = json.loads(line)
            counts[p] += 1
            for word in TERMS.finditer(s):
                hits[p+' | '+word[0]] += 1
            if p == AV+'LibSystem.dll':
                for state in ('ACC ON','ACC OFF','ACC POWER OFF','Illuminate'):
                    if '[MICOM->SYSTEM] '+state+' Message received' in s:
                        evidence.add(state)
            if p.endswith('/GDdNavi.exe'):
                for event in ('MssgCarIllumi On','MssgCarIllumi Off','Map color mode auto',
                              'Map color Day','Map color Night','NAVI BACKUP CANCELED - ACC OFF'):
                    if event in s:
                        evidence.add(event)
    assert sum(counts.values()) == 941310 and all(counts[p] == row['strings'] for p,row in mods.items())
    assert len(evidence) == 10, evidence
    return dict(physical=False, stock_execution=False, entries=len(mods), strings=sum(counts.values()),
                imports=uses, markers=sorted(evidence), matches=hits)


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2, ensure_ascii=False))
