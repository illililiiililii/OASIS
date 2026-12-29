"""Measure desktop PC52 from the raw camera, MMC, W1C and operator traces."""
from hashlib import sha256
import json

from check89_camera import ROOT,explain,complete
from check89_inputs import FACTORY_CONTACT,DESKTOP_CONTACT93
from check89_seek import match_trace
from check89_sync import contact
from check93_cam93 import STATUS_PIN,PINS,PREF

BLOCKED='cce32198b0d748c4b33e165665232774b256f202a425d3e4c1eb81a364827b69'
STEPS=[('consent',DESKTOP_CONTACT93),('position',16800000),('rear',26000000),
       ('clear',27000000),('observe',28000000),('end',29500000)]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def early(key):
    tag='Screen93'+key+'26'
    folder=ROOT/('compare89sync'+tag)
    assert contact(tag)==FACTORY_CONTACT
    assert digest(folder/'lcd.png')==BLOCKED
    assert not (folder/'completion89.json').exists() and not (folder/'rear86.jsonl').exists()
    return dict(status='failed before R',contact=FACTORY_CONTACT,lcd=BLOCKED,uart=digest(folder/'uart.bin'))


def observe(key,mode):
    tag='Desktop93'+key+'26'
    if mode=='media95':
        if key!='Media':
            raise ValueError('only the PC52 desktop at the original consent time')
        tag='Desktop95Media26'
    folder=ROOT/('compare89sync'+tag)
    assert contact(tag)==DESKTOP_CONTACT93
    meta=json.loads((folder/'input89.json').read_bytes())
    assert (meta['profile'],meta['mode'],meta['at'],meta['files'])==('enhanced',mode,26000000,125)
    assert meta['physical'] is False and meta['preference']==PREF and meta['operator89']=='device-poll'
    layout=meta['layout_proof']
    assert layout['renderer']['trial']==STATUS_PIN and layout['renderer']['physical'] is False
    assert layout['source']==PINS['original'] and layout['result']==PINS[mode]
    proof=explain(folder)
    result=proof['completion']
    assert result['navi_ready_at_R'] and proof['returned'] and proof['pairs']>=8
    assert [(name,target) for name,target,_ in result['operator89']]==STEPS
    assert all(0<=tick-target<100000 for _,target,tick in result['operator89'])
    images=result['screenshots']
    assert set(images)=={'consent','map','camera','back','after'}
    for label,value in images.items():
        assert value==digest(folder/(label+'.png'))
    first,full=proof['first_image'],proof['full']
    assert first and full and complete(full) and first['tick']<=full['tick']
    io=match_trace(folder,proof)
    record=io['records'][674]
    assert record['length']==768081 and record['observed_sectors']==record['last']-record['first']+1
    data=dict(mode=mode,trace=proof['hash'],first8=proof['first8'],pairs=proof['pairs'],
              request=proof['request'],clear=proof['clear'],bus=proof['bus'],
              first_image=first,first_number=proof['first_number'],full=full,changes=proof['changes'],
              first_s=round(first['tick']/32768,5),full_s=round(full['tick']/32768,5),
              fat_reads=io['fat_reads'],record674=record,post_dma=proof['post_dma'],
              operator=result['operator89'],screenshots=images,returned=proof['returned'])
    return meta,data


def compare():
    if not __debug__:
        raise ValueError('checks required')
    failed={k:early(k) for k in ('Base','Early')}
    base,a=observe('Base','original')
    alt,b=observe('Early','hot')
    assert all(base[k]==alt[k] for k in ('pins','runs','profile','files','preference','at','dispatcher'))
    assert base['layout_proof']['renderer']==alt['layout_proof']['renderer']
    assert a['record674']['sha256']==b['record674']['sha256']
    return dict(fixed_contact=failed,desktop=[a,b],renderer=STATUS_PIN,
                first_ticks_saved=a['first_image']['tick']-b['first_image']['tick'],
                full_ticks_saved=a['full']['tick']-b['full']['tick'],
                identical={k:a['screenshots'][k]==b['screenshots'][k] for k in a['screenshots']})


if __name__=='__main__':
    print(json.dumps(compare(),indent=2))
