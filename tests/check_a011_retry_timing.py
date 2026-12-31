"""Closed ARM comparison. Attribute slow output to reads without changing any clock."""
from functools import partial
from hashlib import sha256
import json
import sys
from unittest.mock import patch

from check_a011_r10_pressure import Panel,trial,reference
from check_a011_pair import R10,verify_handoff
import check_a011_guide_retry as runner


def observed(g,row):
    row=dict(row)
    row.update(g.metrics())
    row['lost_sessions']=len(row.pop('losses'))
    row.pop('touches')
    times=[t for _,_,t in row.pop('refusal_times')]
    row['first_session_refused']=len(times)
    row['first_session_span_ms']=times[-1]-times[0] if times else 0
    first=g.begin_ack
    trace=[]
    for a,b,c in zip(g.arrivals,g.blits,g.replies,strict=True):
        waits=sum(max(0,min(b,x+dt)-max(a,x)) for x,dt,_,_ in g.input_delays)
        assert 0<=waits<=b-a
        trace.append([a-first,b-first,c-first,waits])
    return dict(summary=row,frames=trace,
                reads=[[x-first,dt,n,ack] for x,dt,n,ack in g.input_delays],
                denied=[[t-first,ack] for _,ack,t in g.attempts],
                accepted=[[t-first,ack] for ack,t in g.submissions])


def collect(path,*args,baseline,matrix,exact=True):
    verify_handoff((path.parent/'i30nav.dll').read_bytes(),R10)
    audio=trial.audio
    packets=tuple(audio.emu.stress_frames(30,180,motion=True))
    digest=sha256()
    for data,_ in packets:
        digest.update(len(data).to_bytes(4,'little'))
        digest.update(data)
    assert digest.hexdigest()==baseline['input_hash']
    def frozen(fps,n,motion):
        assert (fps,n,motion)==(30,180,True)
        return list(packets)
    runs=[]
    class Timing(Panel):
        def setup(self,*values):
            super().setup(*values)
            runs.append(self)
    with patch.object(audio.emu,'stress_frames',frozen),patch.object(audio,'Partial',Timing):
        rows=audio.checked(partial(audio.run_matrix,matrix=matrix),path,*args)
    cases=[]
    for g,row,key in zip(runs,rows,matrix,strict=True):
        result=observed(g,row)
        sample=result['summary']
        old,=[r for r in baseline['cases'] if (r['after'],r['refusals'])==key]
        for k in ('after','refusals','picture_order','video_ack','blit_count','last_blit_gap_ms',
                  'pairs','resources_released','touch_count','acknowledgements'):
            assert sample[k]==old[k],k
        if old['original_complete']:
            assert sample['original_complete'] and sample['sha256']==old['sha256']
        if exact:assert sample==old,{k:(sample.get(k),v) for k,v in old.items() if sample.get(k)!=v}
        cases.append(result)
    return dict(input_hash=digest.hexdigest(),clock=baseline['clock'],
                frame_columns=['sent_ms','blit_ms','ack_ms','overlap_read_ms'],cases=cases)


def run(mode):
    base=reference('r10-guide-'+mode)
    check=partial(collect,baseline=base['session'],matrix=((3,4),(3,5),(1,7)))
    result=runner.verify(check,swipe=True,display_retry=mode=='display')
    assert base['composition']==result['composition']
    assert not any(result[k] for k in ('physical','installed','release'))
    return result


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in (['matrix'],['display']):
        raise ValueError('fixed ARM comparison required')
    print(json.dumps(run(sys.argv[1]),indent=2,allow_nan=False))
