"""Summarise 20M observations from intact COWs. No safety result is recomputed from rank."""
import json
from hashlib import sha256
from check89_camera import ROOT,DOC,complete
from check89_gc_report import report as loader
from check89_sync import MATCHED
from check89_loader_cost import costs

OUT=DOC/'oasis89'
ART='0b4b670f904569506ccb5268d1af70bd1c86962ec1859835191709acfbdc614b'


def observation(name):
    if not __debug__ or name not in MATCHED:raise ValueError('fixed 20M COWs only')
    return checked_observation(name,'compare89syncRef'+name)


def checked_observation(name,tag):
    sibling={'FirstUndo':'compare89syncFirstRestore90','Undo':'compare89syncRestore90'}
    if not __debug__ or name not in MATCHED or tag not in ('compare89syncRef'+name, sibling.get(name,'')) or not tag:
        raise ValueError('fixed 20M COWs only')
    root=ROOT/tag
    assert root.resolve()==root
    def read(suffix):
        f=OUT/(tag+suffix+'.json')
        assert f.resolve()==f
        return json.loads(f.read_bytes())
    def raw(file):
        f=root/file
        assert f.resolve()==f
        return f.read_bytes()
    meta=json.loads(raw('input89.json'))
    result=read('')
    if tag==sibling.get(name):
        assert meta['mode']==result['mode']=='restore90'
        assert meta['runs']==[[322422,152767]] and meta['layout_proof']['after']==meta['runs']
        assert meta['layout_proof']['ownership']==dict(owned=322419,unowned=0,bad=0)
        assert meta['layout_proof']['files']==meta['files']==119
    end=result['completion']
    assert end==json.loads(raw('completion89.json')) and end['navi_ready_at_R']
    assert result['returned'] and result['input']==20_000_000
    assert result['profile']==meta['profile'] and not meta['physical']
    assert meta['files']==(119 if name in ('Stock','FirstUndo','Undo') else 125)
    for key,pin in end['screenshots'].items():
        assert key in ('after','back','camera','consent','map')
        assert sha256(raw(key+'.png')).hexdigest()==pin
    assert len(end['screenshots'])==5
    w=read('-windows')
    l=read('-loader')
    s=read('-seek')
    d=read('-dispatch')
    # Completed records store the ordered timing tuples as JSON arrays.
    assert l==json.loads(json.dumps(loader(tag)))
    assert sha256(raw('mmc89.json')).hexdigest()==w['mmc_sha']
    assert w['loader_sha']==l['source'] and w['tag']==d['tag']==tag
    assert result['first8']==w['first8']==l['verdict']==d['gate']
    assert result['full']==l['full']==d['full'] and complete(result['full'])
    assert result['full']['tick']==s['ticks']==w['finish']
    assert result['bus']['dma']==w['dma']==d['dma']
    assert s['profile']==result['profile'] and s['run_count']==result['breaks']+1
    record=s['records']['674']
    assert record['length']==768081 and record['sha256']==ART
    art,=[v for v in w['gear'] if v['id']==674]
    body,=[v for v in l['gear'] if v['id']==674]
    assert art['total_ticks']==body['header_and_body']
    # Verify every intersecting sector against the MMC trace. The packed
    # layouts read the first seven sectors while loading adjacent artwork.
    assert w==json.loads(json.dumps(costs(tag)))
    assert record['observed_sectors']==art['record_at_read_return']==1501
    if name in ('Select','First'):
        assert art['record_prior_sectors']==7
        assert record['request_span'][0]<art['from_tick']
        assert art['rb_edges'][0]<record['request_span'][1]<art['rb_edges'][1]
    else:
        assert not art['record_prior_sectors']
        assert art['rb_edges']==record['request_span']
    assert art['from_tick']<=art['rb_edges'][0]<=art['rb_edges'][-1]<=art['until']
    if art['fat']:
        assert art['from_tick']<=art['fat_edges'][0]<=art['fat_edges'][1]<art['rb_edges'][0]
    else:assert art['fat_edges'] is None
    first=result['full']
    return dict(tag=tag,files=meta['files'],breaks=result['breaks'],images=end['screenshots'],
                player=d['program'],preference=meta['preference'],request=result['request'],
                fat_reads=art['fat'],fat=art['fat_edges'],data=art['rb_edges'],
                record_span=record['request_span'],prior_sectors=art['record_prior_sectors'],
                read=art['total_ticks'],dma=w['dma'],screen=d['calls']['0x790e0'],
                screen_done=d['calls']['0x79104'],full=first['tick'],rank=first['seq'],
                first8=result['first8'],map_returned=result['returned'])


def collect():
    rows={name:observation(name) for name in MATCHED}
    ref=rows['Stock']
    assert all(r['preference']==ref['preference'] for r in rows.values())
    for key in ('Undo','FirstUndo'):
        r=rows[key]
        assert r['player']==ref['player']
        for k in ('consent','map','back'):
            assert r['images'][k]==ref['images'][k]
    assert rows['First']['images']['consent']==rows['Select']['images']['consent']
    assert rows['Basic']['images']['consent']==ref['images']['consent']
    return dict(physical=False,ticks_per_second=32768,art=ART,cases=rows)


if __name__=='__main__':
    payload=collect()
    path=OUT/'restored89-camera.json'
    data=(json.dumps(payload,indent=2)+'\n').encode()
    if path.exists():assert path.read_bytes()==data
    else:
        with path.open('xb') as f:f.write(data)
    for key,v in payload['cases'].items():
        print(key,v['fat_reads'],v['read'],v['full'],v['first8'])
