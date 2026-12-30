"""Pair both orders of the private PC50 runs without hiding navigation clock changes."""
import json
from pathlib import Path
from statistics import mean

DOC=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'


def summarize(first,second):
    items=[]
    for pair in (first,second):
        assert pair['mode']==2 and not pair['trial']['overall']['different']
        assert pair['trial']['overall']['avoided']>0 and not pair['baseline']['overall']['requests']
        assert pair['exact']==(not any(x['changed']for group in (
            pair['baseline']['vs_panel2'],pair['trial']['vs_panel2'],pair['changes']) for x in group))
        for mode,key,side in ((0,'baseline','first'),(2,'trial','second')):
            s,run=pair[key],pair[side]
            assert s['source']==run['source'] and s['engine']=='08ac4723c3ef98b53aad88d65584abad8f6faf1bb71e0d2210abb527ab636177' and s['minimum']==0
            assert s['ready_s']==run['start_to_ready'] and int(run['number'])==int(s['panel'])
            assert len(run['input_to_target_ms'])==6
            items.append(dict(index=int(s['panel']),mode=mode,
                    wall_s=s['overall']['wall_s'],thread_s=s['overall']['thread_s'],
                    boot_s=s['stages'][0]['wall_s'],actions_cpu_s=s['actions']['thread_s'],
                    ready_s=s['ready_s'],stores=s['overall']['store_helper'],avoided=s['overall']['avoided'],
                    fm_ms=run['input_to_target_ms'][0],return_ms=run['input_to_target_ms'][3],
                    target_sum_ms=round(sum(run['input_to_target_ms']),3)))
    runs=sorted(items,key=lambda row:row['index'])
    assert [row['mode'] for row in runs]==[0,2,2,0] and len({row['index'] for row in runs})==4
    averages={}
    for k in ('wall_s','thread_s','boot_s','actions_cpu_s','ready_s','fm_ms','return_ms','target_sum_ms'):
        a,b=(mean(row[k] for row in runs if row['mode']==mode)for mode in (0,2))
        averages[k]=dict(original=round(a,6),candidate=round(b,6),change_pct=round(100*(b/a-1),3),
                         paired_pct=[round(100*(x[k]/y[k]-1),3)for x,y in ((runs[1],runs[0]),(runs[2],runs[3]))])
    return dict(rows=runs,averages=averages,exact=first['exact'] and second['exact'],
                direct_differences=[[r for r in pair['changes']if r['changed']] for pair in (first,second)])


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    pairs=[json.loads((DOC/f'pages96-{index}.json').read_bytes())for index in (30,31)]
    for pair,original in zip(pairs,(29,33),strict=True):
        base=json.loads((DOC/f'pages96-{original}.json').read_bytes())
        assert base['mode']==0 and base['trial']==pair['baseline']
    print(json.dumps(summarize(*pairs),indent=2,allow_nan=False))
