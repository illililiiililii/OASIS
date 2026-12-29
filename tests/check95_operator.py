"""Use the actual PC52 bt-media95 launcher path in a private, disconnected guest."""
import json
import re
import sys

from check95_media import ROOT,audit
from check95_av import run


def receipt(number,letter,*,layers=False):
    panel=audit(number,letter,layers=layers)
    output=(ROOT/('av95'+letter+'.out')).read_bytes().splitlines()
    assert output[0].startswith(b'seed ready bt-status ') and output[1]==b'prompt94 ready'
    assert output[2].startswith(b'media95 ') and sum(s.startswith(b'media95 ')for s in output)==1
    assert not any(s.startswith((b'reads95 ',b'scan95 ',b'rear94 '))for s in output)
    cost=re.fullmatch(rb'media95 149463 ([0-9]+\.[0-9]{1,3})',output[2])
    assert cost and float(cost[1])>0
    return dict(panel=panel,prepare_s=float(cost[1]),seed=output[0].decode('ascii'))


def corners():
    from PIL import Image,ImageChops
    def frame(n,name):
        with Image.open(ROOT/f'av95-{n}'/(name+'.png')) as im:
            return im.crop((0,80,800,480))
    actual=frame(7,'dmb-current')
    reference=frame(6,'dmb-current')
    assert ImageChops.difference(reference,frame(7,'dmb')).getbbox() is None
    delta=ImageChops.difference(actual,reference)
    points=[(i%800,i//800)for i,p in enumerate(delta.get_flattened_data())if p!=(0,0,0)]
    assert len(points)==48 and delta.getbbox()==(64,80,737,152)
    assert all(actual.getpixel(p)==(0,0,0)for p in points)
    assert all(min(x-64,736-x)<5 and min(y-80,151-y)<5 for x,y in points)
    prior=frame(7,'position2')
    return dict(dmb_current_changed=len(points),black=48,bounds_on_lcd=[64,160,737,232],
                reference_equal_to_prior_map=sum(reference.getpixel(p)==prior.getpixel(p) for p in points))


def compare():
    from check95_media import compare as controls
    baseline=controls()
    reports=[]
    for number,letter,condition in [('6','f','tuner_removed'),('7','g','rf_off')]:
        report=receipt(number,letter)
        old=baseline[condition]
        steps=report['panel']['steps']
        control=old if condition=='rf_off' else audit('4','d')
        report['tuner_control']='av95b' if condition=='rf_off' else 'av95d'
        if condition=='tuner_removed':
            # av95a predates tuner counters. Do not assume status from the button.
            assert all(s['tuners'] is None for s in old['steps'])
            assert control['mismatch']==['dmb','position2','dmb-current','fm1-back','position3','fm1-current']
        assert len(steps)==len(old['steps'])==12
        for step,prior in zip(steps,control['steps'],strict=True):
            assert (step['step'],step['expected'])==(prior['step'],prior['expected'])
            assert len(step['tuners'])==len(prior['tuners'])==2
            assert all((a['present'],a['signal'])==(b['present'],b['signal'])
                       for a,b in zip(step['tuners'],prior['tuners'],strict=True))
        if condition=='rf_off':
            assert all(t['reads'] and t['writes'] for t in steps[6]['tuners'])
            assert steps[6]['tuners'][1]['requests']>0
        else:
            assert all(not any(t[k] for k in ('present','reads','writes','requests')) for s in steps for t in s['tuners'])
        reports.append(dict(condition=condition,baseline_mismatch=old['mismatch'],
                            original_still_min_s=old['still_min_s'],**report))
    return dict(profile='PC52 bt-media95',phone=False,results=reports,
                both_match=all(not r['panel']['mismatch']for r in reports))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    if sys.argv[1:]==['compare']:
        print(json.dumps(compare(),indent=2,allow_nan=False))
    elif sys.argv[1:2]==['audit']:
        print(json.dumps(receipt(*sys.argv[2:]),indent=2,allow_nan=False))
    else:
        number,mode=sys.argv[1:]
        if mode not in ('absent','rf'):
            raise ValueError('explicit control required')
        run(number,mode,media=True)
