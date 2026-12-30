"""Check the complete pre-display gap separately from the existing first-eight test."""
from hashlib import sha256
import json
from pathlib import Path

from check94_camera import STEPS,STATUS_PIN,PINS,PREF
from check89_path import dispatch

ROOT=Path(__file__).resolve().parents[2]/'Workspace/astra92'
DOC=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'
BLACK=sha256(bytes(800*480*3)).hexdigest()


def examine(key,mode):
    path=ROOT/('rear96'+key)/('compare89sync'+key)
    assert path.resolve(strict=True)==path
    meta=json.loads((path/'input89.json').read_bytes())
    complete=json.loads((path/'completion89.json').read_bytes())
    audited=json.loads((DOC/f'rear96{key}.json').read_bytes())
    assert audited['key']==key and audited['ready'] and audited['returned']
    assert audited['warning']==8005 and audited['guide']==15218
    assert audited['first']==audited['full'] and audited['first']['during']
    assert audited['first']['edge']=='dma'
    assert (meta['mode'],meta['profile'],meta['files'],meta['preference'])==(mode,'enhanced',125,PREF)
    assert meta['operator89']=='device-poll' and meta['physical'] is False
    layout=meta['layout_proof']
    assert layout['renderer']['trial']==STATUS_PIN and layout['renderer']['physical'] is False
    assert layout['source']==PINS['original'] and layout['result']==PINS[mode]
    assert complete['navi_ready_at_R'] and [(x,y)for x,y,z in complete['operator89']]==STEPS
    request=complete['operator89'][2][2]
    raw=(path/'rear86.jsonl').read_bytes()
    rows=[e for e in map(json.loads,raw.splitlines()) if e['event']=='camera75']
    n=audited['full']['index']
    assert len(rows)%2==0 and len(rows)>=2*n and n>1
    assert rows[0]['ticks']==request+audited['dma']['ticks']
    assert rows[2*n-2]['ticks']==request+audited['full']['ticks']
    for i,row in enumerate(rows):
        seq=i//2+1
        assert row['seq']==seq and row['edge']==('dma','w1c')[i%2]
        assert row['isp']['frames']==seq and row['isp']['irq']==seq-1+i%2
        assert row['isp']['active'] and not row['isp']['rejected']
        assert row['video_number']==row['expected']==seq-1
        if seq<n:
            assert row['keys']==0 and row['number'] is None and row['rgb']==row['base']==BLACK
        else:
            assert row['keys']==360777 and row['number']==row['expected'] and row['rgb']!=BLACK
            assert row['primary565']==rows[-1]['primary565'] and row['base']==rows[-1]['base']
    draw=(path/'draw89.json').read_bytes()
    events=json.loads(draw)
    owner,=[e for e in events if e.get('pc')=='0x53780']
    show,_=dispatch([e for e in events if e.get('pc')=='0x534e0'])
    assert owner['owner']==show['owner'] and owner['thread']==show['thread']
    record=audited['record674']
    assert record['observed_sectors']==1501
    first,last=record['request_span']
    stamps=[0,first,last,owner['tick']-request,show['tick']-request,audited['full']['ticks']]
    assert stamps==sorted(stamps)
    return meta,complete['screenshots'],dict(key=key,frames=len(rows)//2,black=n-1,
        raw=sha256(raw).hexdigest(),draw=sha256(draw).hexdigest(),resource=record['sha256'],
        foreground=rows[-1]['primary565'],passed=audited['passed'],full=audited['full'],
        phases_ticks=[b-a for a,b in zip(stamps,stamps[1:])])


def compare():
    if not __debug__:
        raise ValueError('assertions required')
    a,images,x=examine('Desktop93Base26','original')
    b,other,y=examine('Desktop95Media26','media95')
    assert all(a[k]==b[k] for k in ('at','pins','runs','files','profile','preference','dispatcher'))
    assert a['layout_proof']['renderer']==b['layout_proof']['renderer']
    assert x['resource']==y['resource'] and x['foreground']==y['foreground']
    assert not x['passed'] and y['passed']
    return dict(phases=['to first sector 674','sector request span','to renderer','to message 29/4','to full'],
                control=x,candidate=y,images={k:v==other[k] for k,v in images.items()},
                saved_ticks=x['full']['ticks']-y['full']['ticks'])


if __name__=='__main__':
    print(json.dumps(compare(),indent=2,allow_nan=False))
