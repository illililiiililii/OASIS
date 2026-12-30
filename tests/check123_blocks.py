"""Order every credit against actual accepted 20 ms writes. Closed CE only."""
from array import array
import json
import sys
from unittest.mock import patch
from check117_voice import PREFIX,Voice117,TRACE,renderer,main,ROOT,audit,grade
from oasis64_stages import ROW

BASE=PREFIX+'RefillDeep'
CANDIDATE=BASE+'Commit'


def suffix(prime,scan,serial,queue,nine,extra=''):
    from check136_profiles import validate
    validate(extra,queue,nine)
    if nine and not queue or queue and not serial or serial and not scan or scan and not prime:
        raise ValueError('missing required guidance profile')
    return ('PrimeScanSerialQueueNine' if nine else 'PrimeScanSerialQueue' if queue else 'PrimeScanSerial' if serial else 'PrimeScan' if scan else 'Prime' if prime else '')+extra


def run(n,prime=False,scan=False,serial=False,queue=False,nine=False,extra=''):
    tag=CANDIDATE+suffix(prime,scan,serial,queue,nine,extra)+n
    if (ROOT/tag).exists():
        raise ValueError('fresh isolated evidence only')
    with patch.dict(renderer.PROFILES,{56:TRACE}):
        main(tag,'retire','stages',guest=Voice117,home=True,renderer=56)


def proof(n,commit,prime=False,scan=False,serial=False,queue=False,nine=False,extra=''):
    folder=ROOT/((CANDIDATE if commit else BASE)+suffix(prime,scan,serial,queue,nine,extra)+n)
    report=audit(n,waiting=True,present109=True,worker='Worker',guidance117=True,
                 refill120=True,deep121=True,commit123=commit,prime125=prime,scan127=scan,serial128=serial,queue132=queue,nine135=nine,extra=extra)
    data=json.loads((folder/'closed89.json').read_bytes())
    trace=(folder/'test.serial.log').read_bytes()
    for mark in (b'Android Auto projection listener stopped.',b'event=manual_session_ended_window_destroyed'):
        assert trace.count(mark)==1
    assert data['guidance117']==[[1,44100,2,16]]
    return dict(**grade(data,report),**ordered(folder,data,report,commit,trace)),data


def ordered(folder,data,report,commit,trace):
    end,=[m[0] for m in data['ledger'] if m[1:]==['rx',0,16,'']]
    assert 0<=data['end']-end<2_001_307
    start=report['peer']['prompt'][0][0]
    sequence=[(t,op,value,size) for ns,t,op,ch,value,size,_,_ in
              ROW.iter_unpack((folder/'stages64.bin').read_bytes()) if ch==4 and op in (72,73)]
    assert sequence and len(sequence)%2==0
    accepted=[]
    for (t,op,a,b),(u,p,r,s) in zip(sequence[::2],sequence[1::2],strict=True):
        assert t>=start and t<=u and (op,p,a,b,s)==(72,73,0,3840,3840)
        if not r:accepted.append(u)
    packets=[t for t,op,ch,code,_ in data['ledger'] if (op,ch,code)==('tx',6,0)]
    credits=[t for t,op,ch,code,_ in data['ledger'] if (op,ch,code)==('rx',6,0x8004)]
    stop,=[t for t,op,ch,code,_ in data['ledger'] if (op,ch,code)==('tx',6,0x8002)]
    assert len(packets)==len(credits)==12 and stop==credits[-1]
    assert all(t<=stop for t in accepted)
    if commit:
        assert len(accepted)==12
        assert all(q<=t<=a for q,t,a in zip(packets,accepted,credits,strict=True))
    else:
        assert len(accepted)==11 and credits[0]<accepted[0]
    def relative(seq):return [x-start for x in seq]
    raw=array('h',(folder/'pilot44100.pcm').read_bytes())
    active=sum(1 for x,y in zip(raw[::2],raw[1::2],strict=True) if x or y)
    return dict(submitted=len(accepted),refused=len(sequence)//2-len(accepted),
                writes=relative(accepted),packets=relative(packets),credits=relative(credits),
                stop=stop-start,nonzero_wave_frames=active,
                goodbyems=round((data['end']-end)*1000/32768,3),
                failed_reads=trace.count(b'ReadDMA failed'),pending=data['pending_at_exit'],
                signal=report)


def compare(n,prime=False,scan=False,serial=False,queue=False,nine=False,extra=''):
    ref,d=proof('1',False)
    candidate,c=proof(n,True,prime,scan,serial,queue,nine,extra)
    for k in ('video_au_digest','channels','guide','video','goodbye','clock_hz'):
        assert candidate['signal'][k]==ref['signal'][k]
    for k,f in (('ack','h264_sha256'),('surfaces','sha256')):
        assert [x[f] for x in d[k]]==[x[f] for x in c[k]]
    assert [x['image'] for x in d['navi']['events']]==[x['image'] for x in c['navi']['events']]
    assert candidate['nonzero_wave_frames']>ref['nonzero_wave_frames']
    result=dict(physical=False,synthetic=True,equal_frames=30,reference=ref,candidate=candidate)
    if prime:
        from pathlib import Path
        control=compare('1')
        doc=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'
        assert control==json.loads((doc/'wave123-commit.json').read_bytes())
        assert control['reference']==ref
        result['ordered_control']=control['candidate']
        result['prime125']=True
        for previous in (ref,result['ordered_control'],candidate):
            assert previous['pending']==0
            assert previous['refused']==0
    return result


if __name__=='__main__':
    action,n=sys.argv[1:]
    if not __debug__ or not n.isascii() or not n.isdecimal():raise ValueError('numbered trial required')
    if action=='run':run(n)
    elif action=='prime':run(n,True)
    elif action=='scan':run(n,True,True)
    elif action=='serial':run(n,True,True,True)
    elif action=='queue':run(n,True,True,True,True)
    elif action=='nine':run(n,True,True,True,True,True)
    elif action.startswith('trial-'):
        from check136_profiles import PROFILES
        extra=action[6:]
        run(n,True,True,True,True,PROFILES[extra][1],extra)
    elif action=='compare125':print(json.dumps(compare(n,True),indent=2))
    elif action=='control' and n=='1':print(json.dumps(proof(n,False)[0],indent=2))
    elif action=='compare':print(json.dumps(compare(n),indent=2))
    else:raise ValueError('run, control or compare')
