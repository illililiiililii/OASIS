"""Early R while PC52 is still loading. Never credit frames after R is released."""
import json

from check94_camera import (ROOT, DESKTOP_CONTACT93, PINS, PREF, STATUS_PIN, contact,
                            digest, explain, match_trace, complete)

TARGETS=[('consent',DESKTOP_CONTACT93),('position',16800000),('rear',20000000),
         ('clear',21000000),('observe',22000000),('end',23500000)]


def observe(tag, mode):
    folder=ROOT/('compare89sync'+tag)
    assert contact(tag)==DESKTOP_CONTACT93
    meta=json.loads((folder/'input89.json').read_bytes())
    assert (meta['profile'],meta['mode'],meta['at'],meta['files'])==('enhanced',mode,20000000,125)
    assert meta['physical'] is False and meta['preference']==PREF and meta['operator89']=='device-poll'
    layout=meta['layout_proof']
    assert layout['renderer']['trial']==STATUS_PIN and layout['renderer']['physical'] is False
    assert layout['source']==PINS['original'] and layout['result']==PINS[mode]
    proof=explain(folder)
    result=proof['completion']
    assert proof['returned'] and proof['pairs']>=8
    assert [(name,target) for name,target,_ in result['operator89']]==TARGETS
    assert all(0<=tick-target<100000 for _,target,tick in result['operator89'])
    images=result['screenshots']
    assert set(images)=={'consent','map','camera','back','after'}
    for label,value in images.items():
        assert value==digest(folder/(label+'.png'))
    duration=proof['clear']-proof['request']
    assert [entry[2] for entry in result['operator89'][2:4]]==[proof['request'],proof['clear']]
    first,full=proof['first_image'],proof['full']
    assert first and full and complete(full) and first['tick']<=full['tick']
    io=match_trace(folder,proof)
    record=io['records'][674]
    assert record['length']==768081 and record['observed_sectors']==record['last']-record['first']+1
    data={k:proof[k] for k in ('mode','hash','pairs','request','clear','bus','first8','first_image',
                               'first_number','full','changes','before_dma','post_dma','returned')}
    for key,point in [('first',first),('full',full)]:
        data[key+'_s']=round(point['tick']/32768,6)
        data[key+'_minus_clear_ms']=round((point['tick']-duration)*1000/32768,3)
        data[key+'_during_R']=point['tick']<duration
    data.update(operator=result['operator89'],screenshots=images,navigation_ready=result['navi_ready_at_R'],
                record674=record,fat_reads=io['fat_reads'],held_ticks=duration)
    return meta,data


def report():
    if not __debug__:
        raise ValueError('checks required')
    base,a=observe('Desktop93Base20','original')
    alt,b=observe('Desktop95Media20','media95')
    assert all(base[k]==alt[k] for k in ('pins','runs','profile','files','preference','at','dispatcher'))
    assert base['layout_proof']['renderer']==alt['layout_proof']['renderer']
    assert a['record674']['sha256']==b['record674']['sha256']
    assert not a['first_during_R'] and not a['full_during_R'] and not a['navigation_ready']
    return dict(renderer=STATUS_PIN,physical=False,ticks_per_second=32768,desktop=[a,b],
                first_ticks_saved=a['first_image']['tick']-b['first_image']['tick'],
                full_ticks_saved=a['full']['tick']-b['full']['tick'])


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
