"""Replay the matched PC camera results. Do not infer cleanup from a good LCD."""
from check89_camera import ROOT,DOC,sha256,json
from check89_paint import DIGEST,ENTRY,SITE
import sys


def audit(label):
    from check89_sync import PAINT
    if not __debug__ or label not in PAINT:
        raise ValueError('closed experiment')
    when,direct=PAINT[label]
    name='compare89sync'+label
    p=ROOT/name
    assert p.resolve()==p
    out=DOC/'oasis89'
    def source(filename):
        return json.loads((p/(filename+'.json')).read_bytes())
    r=json.loads((out/(name+'.json')).read_bytes())
    meta=source('input89')
    recorded=meta['layout_proof']
    assert meta['physical'] is False and recorded['pc_only'] is True
    assert recorded['program']==DIGEST[direct]==meta['dispatcher']
    assert recorded['site']==SITE and recorded['symbols']['paint89']==ENTRY
    assert meta['profile']=='select89' and meta['at']==int(when)*1000000
    assert r['hash']==sha256((p/'rear86.jsonl').read_bytes()).hexdigest()
    assert r['completion']==source('completion89') and r['completion']['navi_ready_at_R']
    assert r['returned'] and r['full'] and r['full']['warning']+r['full']['guide']==23223
    assert r['full']['keys']==360777 and r['full']['count_match']
    calls=source('paint89')
    a,b=calls[0],calls[-1]
    assert [v['pc'] for v in calls]==(['0x530cc','0x530d0'] if direct else
                                      ['0x530cc','0x78d38','0x790e0','0x530d0'])
    assert a['stack']==b['stack'] and a['dc'] and a['handle']
    assert all({k:v for k,v in x.items() if k not in ('tick','pc','dc','stack')}==
               {k:v for k,v in a.items() if k not in ('tick','pc','dc','stack')} for x in calls)
    log=source('draw89')
    rows=[v for v in log if v['kind']=='direct89']
    def first(pc):
        v,=[v for v in log if v.get('pc')==hex(pc) and v['thread']==a['thread']]
        return v['tick']
    if direct:
        assert [int(v['pc'],16) for v in rows]==[0xb1288,0xb128c,0xb129c,0xb12a4,0xb12ac]
        assert all(v['thread']==a['thread'] and v['sp']==a['stack']-64
                   and v['dest']==a['dc'] and v['renderer']==a['renderer']
                   and v['temp']==rows[0]['temp'] for v in rows)
        assert rows[0]['temp'] and rows[0]['temp']!=a['dc']
        assert rows[0]['r0']==a['dc'] and rows[1]['r0'] and rows[2]['r0']==a['handle'] and rows[3]['r0']
        assert not any(v.get('pc')=='0x790e0' and a['tick']<=v['tick']<=b['tick'] for v in log)
        start,stop=rows[0]['tick'],rows[1]['tick']
    else:
        assert not rows
        start,stop=first(0x790e0),first(0x79104)
    assert a['tick']<=start<=stop<=b['tick']
    t=r['request']
    result=dict(tag=name,layout=recorded,pins=meta['pins'],inputs=r['completion']['operator89'],
                rear=r['hash'],draw=sha256((p/'draw89.json').read_bytes()).hexdigest(),
                objects=sha256((p/'paint89.json').read_bytes()).hexdigest(),start=a['tick']-t,
                copy=start-t,copy_end=stop-t,includes_final_cleanup=not direct,
                finish=b['tick']-t,elapsed=b['tick']-a['tick'],first_image=r['first_image'],
                first_full=r['full'],gate=r['first8'],first_dma=r['bus']['dma'],
                after_first_dma=r['full']['tick']-r['bus']['dma'])
    path=out/(name+'-copy.json')
    blob=(json.dumps(result,indent=2)+'\n').encode()
    if path.exists():assert path.read_bytes()==blob
    else:
        with path.open('xb') as f:f.write(blob)
    print(label,result['gate'],result['start'],result['elapsed'],result['after_first_dma'])
    return result


if __name__=='__main__':
    if sys.argv[1:] in (['pair'],['pair26']):
        a,b=[audit(n+sys.argv[1][4:]) for n in ('PaintControl','PaintDirect')]
        assert a['pins']==b['pins']
        for k in ('site','symbols','text','extension','fat','call_sector','sectors'):
            assert a['layout'][k]==b['layout'][k]
        assert a['inputs'][:3]==b['inputs'][:3]
        records=[json.loads((DOC/'oasis89'/(v['tag']+'.json')).read_bytes()) for v in (a,b)]
        screens=[v['completion']['screenshots'] for v in records]
        assert set(screens[0])=={'after','back','camera','consent','map'} and screens[0]==screens[1]
        assert all(v['pairs']==64 and v['returned'] for v in records)
        print('same first three inputs, both 64 pairs, five screenshots identical')
        print('elapsed ticks saved in first paint',a['elapsed']-b['elapsed'])
    else:audit(*sys.argv[1:])
