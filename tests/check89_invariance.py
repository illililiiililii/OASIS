"""Did the new .061 message observer perturb the failing 20M boot? PC files only."""
import json
from hashlib import sha256
from check89_camera import DOC,ROOT

BASE='compare89gc89hold20'
OBS='compare89gc89path20'
FIX=('compare89syncHold','compare89syncPath')
GROUP=('compare89syncReference','compare89syncGrouped')
TABLES=(GROUP[0],'compare89syncTables')
SCALARS=(GROUP[0],'compare89syncScalars')
WRITES=(GROUP[0],'compare89syncWrites')
REGISTERS=(GROUP[0],'compare89syncRegisters')
SERIAL=('compare89syncSerial','compare89syncSerialCells')
CADENCE=('compare89syncCadence','compare89syncCadenceFast')
PUBLISH=('compare89syncPublish','compare89syncPublishFast')
REPEAT=('compare89syncRepeatPlain','compare89syncRepeatFast')
CACHE='compare89syncCacheOnly'
TAIL='compare89syncTail'
STRICT=(*PUBLISH,*REPEAT,CACHE,TAIL)
CELLS=(CADENCE[1],PUBLISH[1],REPEAT[1],TAIL)
OBSERVED=(*CADENCE,*STRICT)
TRIALS=(*GROUP,TABLES[1],SCALARS[1],WRITES[1],REGISTERS[1],*SERIAL,*OBSERVED)
PAIRS={'baseline':(BASE,OBS),'fixed':FIX,'group':GROUP,'tables':TABLES,'scalars':SCALARS,
       'writes':WRITES,'registers':REGISTERS,'serial':SERIAL,'cadence':CADENCE,'publish':PUBLISH,
       'repeat':REPEAT,'cache':(REPEAT[0],CACHE),'suffix':(REPEAT[1],TAIL),
       'replay':(PUBLISH[0],REPEAT[0]),'growth':(REPEAT[0],TAIL),
       'historical':(PUBLISH[1],TAIL),'cells':(CACHE,REPEAT[1])}


def encode(data):
    raw=json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    return sha256(raw).hexdigest()


def snapshot(tag):
    assert tag in (BASE,OBS,*FIX,*TRIALS)
    p=ROOT/tag
    assert p.resolve()==p
    def load(name):
        return json.loads((p/(name+'.json')).read_bytes())
    def digest(name):
        return sha256((p/name).read_bytes()).hexdigest()
    inp=load('input89')
    assert not inp['physical'] and inp['at']==20000000 and inp['mode']=='boot'
    assert inp['profile']=='enhanced' and inp['trace']=='trace'
    if tag in (*FIX,*TRIALS):assert inp['operator89']=='device-poll'
    if tag in (*SERIAL,*OBSERVED):assert inp['serial_ticks']==32768
    if tag in OBSERVED:assert inp['preview_ticks']==8192
    if tag in STRICT:assert inp['strict_publication'] is True
    if tag==TAIL:assert inp.pop('uart_suffix') is True
    if tag in (*CELLS,CACHE):assert inp.pop('preview_cache') is True
    if tag==GROUP[1]:assert inp.pop('exception_groups')==[3,5]
    if tag in (TABLES[1],REGISTERS[1],SERIAL[1],*CELLS):assert inp.pop('cp15_cells') is True
    if tag in (SCALARS[1],REGISTERS[1],SERIAL[1],*CELLS):assert inp.pop('scalar_cells') is True
    if tag in (WRITES[1],REGISTERS[1],SERIAL[1],*CELLS):assert inp.pop('write_cell') is True
    if tag in (OBS,FIX[1],*TRIALS):
        from check89_path import AV
        assert inp.pop('dispatcher')==AV
    case=json.loads((DOC/'oasis89'/(tag+'.json')).read_bytes())
    completed=load('completion89')
    assert case['completion']==completed and completed['navi_ready_at_R']
    assert case['returned'] and case['hash']==digest('rear86.jsonl')
    mmc=load('mmc89')
    assert len(mmc)==completed['reads']
    common=[]
    for event in load('draw89'):
        if event['kind']=='producer' and event['pc']!='0x78d38':
            common.append(event)
    assert [e['pc'] for e in common]==['0x53780','0x5314c','0x53168','0x5317c',
            '0x53180','0x53194','0x790e0','0x79104']
    return dict(inputs=encode(inp),end=completed['end'],lcd=completed['screenshots'],
                usagedma=case['bus'],request=case['request'],release=case['clear'],
                mmc=encode([m[:4] for m in mmc]),reads=len(mmc),
                rear=case['hash'],ddi=digest('ddi76.jsonl'),files=digest('gc89.json'),
                owners=encode(common),pairs=case['pairs'],first8=case['first8'],
                first_complete=case['full'])


def compare(mode='baseline'):
    if not __debug__:raise ValueError('assertions required')
    one,two=PAIRS[mode]
    group=one in (GROUP[0],SERIAL[0],CADENCE[0],*STRICT)
    fixed=group or mode=='fixed'
    a,b=map(snapshot,(one,two))
    if fixed:
        for state,tag in ((a,one),(b,two)):
            data=json.loads((ROOT/tag/'completion89.json').read_bytes())
            seq=data['operator89']
            assert [v[0] for v in seq]==['consent','position','rear','clear','observe','end']
            assert seq[2][2]==state['request'] and seq[3][2]==state['release']
            state['operator89']=seq
            if group:state['faults']=data['faults']
            if tag in OBSERVED:
                f=ROOT/tag/'samples89.json'
                preview=data['cadence89']
                assert preview['period']==8192 and sha256(f.read_bytes()).hexdigest()==preview['digest']
                assert preview['count']==len(json.loads(f.read_bytes())) and len(preview['numbers'])>=2
                state['cadence89']=preview
            if tag in (*SERIAL,*OBSERVED):
                report=data['serial89']
                assert report['period']==32768 and 0<report['ready']<state['request']
                state['serial89']=report
                state['uart']=sha256((ROOT/tag/'uart.bin').read_bytes()).hexdigest()
    assert a['inputs']==b['inputs']
    delta=[k for k in a if a[k]!=b[k]]
    print('observation differences:',delta)
    if not fixed:assert a['first8'].startswith('FAIL') and a['first_complete']['seq']==5
    p=DOC/'oasis89'/(mode+'20.json' if group else 'path20-'+mode+'.json')
    result=dict(original=one,observed=two,invariant=not delta,
                equal={k:v for k,v in a.items() if k not in delta},
                conflicts={k:[a[k],b[k]] for k in delta})
    if group:
        result['cost']=[]
        for tag in (one,two):
            data=json.loads((ROOT/tag/'completion89.json').read_bytes())
            assert not (ROOT/tag/'host89.json').exists()
            result['cost'].append({k:data[k] for k in ('end','cpu_ns','wall_ns')})
            if tag in STRICT:
                assert data['replace_retries']>=0
                result['cost'][-1]['replace_retries']=data['replace_retries']
    out=(json.dumps(result,indent=2)+'\n').encode()
    if p.exists():assert out==p.read_bytes()
    else:
        with p.open('xb') as f:f.write(out)
    if delta:raise RuntimeError('do not attribute timings to the original reproduction')


if __name__=='__main__':
    import sys
    if len(sys.argv)>2 or (len(sys.argv)==2 and sys.argv[1] not in PAIRS):
        raise ValueError('pinned CE observations only')
    compare(*sys.argv[1:])
