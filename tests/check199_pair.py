"""Cross-check both closed traces. Report gap and marker loss even with full credit."""
import json
import sys
from check199_capture import ROOT,audit,tag_for,pilot
from check199_landmarks import review


def compare(fixed,packet,rejoin=None):
    if not __debug__:
        raise RuntimeError('enabled checks required')
    cases={}
    trials=[('TraceFixed',fixed),('TracePacket',packet)]
    if rejoin is not None:
        trials.append(('TraceRejoinPacket',rejoin))
    for key,n in trials:
        row=audit(key,n)
        result=review(key,n)
        row['markers']={k:{a:v for a,v in r.items() if a not in ('positions','last')}
                        for k,r in result.items()}
        cap=json.loads((ROOT/tag_for(key,n)/'closed89.json').read_bytes())
        row['focus']=[d[1] for d in cap['external']['decisions']]
        assert not cap['external']['automatic_resume_tested']
        row['automatic_resume_tested']=False
        row['wave_events']=[e for e in cap['wave'] if e[1]!=9]
        row['rejoin_tick']=cap['external']['decisions'][-1][2]
        row['max_dma_lateness_ticks']=max(t-p for t,p,*_ in cap['bus']['events'] if p is not None)
        row['dma_spans']=cap['capture']['dma_periods']
        row['tick_hz']=json.loads((ROOT/tag_for(key,n)/'clock89.json').read_bytes())['tick_hz']
        assert row['tick_hz']==32768
        row['missing_bytes']=[(i+1)*2048*6-s for i,s in enumerate(row['writes']['by_credit'])]
        assert all(0<=v<3840 for v in row['missing_bytes'])
        assert row['missing_bytes'][-1]==len(pilot())*6-row['writes']['accepted_bytes']
        cases[key]=row
    a,b=cases['TraceFixed'],cases['TracePacket']
    assert a['pilot']==b['pilot'] and a['focus']==b['focus']==[6,2,6]
    assert a['writes']['short']==0 and a['missing_bytes'][-1]==1536
    assert b['writes']['short']==12 and b['missing_bytes']==[0]*12
    if rejoin is not None:
        c=cases['TraceRejoinPacket']
        assert c['pilot']==b['pilot'] and c['focus']==b['focus']
        assert c['writes']['short']==12 and c['missing_bytes']==[0]*12
        for run in (b,c):
            events=run['wave_events']
            assert events[1][0]<run['rejoin_tick']
            assert [e[1:] for e in events]==[[12,44100,0],[6,44100,0]]*(2 if run is b else 1)
        assert b['wave_events'][2][0]>b['rejoin_tick']
    return cases


if __name__=='__main__':
    print(json.dumps(compare(*sys.argv[1:]),indent=2))
