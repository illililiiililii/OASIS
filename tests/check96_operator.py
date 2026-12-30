"""Measure the returned96 guidance driver with and without the verified media layout."""
import json
import re
import sys

from copy import copy
from hashlib import sha256
from unittest.mock import patch
import check95_av
from check95_layers import Native89,analyze,corner_pixels
from check95_media import ROOT,audit


def observe(number,guide):
    """Keep the last scanout even if a failed transition never changes the LCD."""
    if not __debug__ or guide not in ('returned96','media96'):
        raise ValueError('select PC52 guidance driver')
    captured={}
    draw=Native89.__call__
    last=None
    def collect(native,display,scanout):
        nonlocal last
        result=draw(native,display,scanout)
        snapshot=copy(display)
        snapshot._last_scanout=snapshot._last_capture=None
        snapshot._native89=snapshot._snapshot_reader=None
        last=(result[1],snapshot,scanout)
        return result
    class Panel(check95_av.Media):
        def after_poll(self,g):
            count=len(self.rows)
            super().after_poll(g)
            if len(self.rows)!=count:
                name=self.rows[-1]['name']
                assert name not in captured and last is not None
                captured[name]=last
    with patch.object(Native89,'__call__',collect),patch.object(check95_av,'Media',Panel):
        check95_av.run(number,'rf',guide=guide)
    folder=ROOT/('av95-'+number)
    rows=json.loads((folder/'record.json').read_bytes())['rows']
    assert list(captured)==[s['name']for s in rows] and len(rows)==12
    proof={}
    for row in rows:
        name=row['name']
        result=analyze(*captured[name])
        assert result['frame']==row['frame']
        proof[name]=result
    with (folder/'planes96.json').open('x')as f:
        json.dump(proof,f,indent=2)


def receipt(number,letter,guide):
    if guide not in ('returned96','media96') or not __debug__:
        raise ValueError('independent PC52 profiles required')
    report=audit(number,letter,guide=guide)
    lines=(ROOT/('av95'+letter+'.out')).read_bytes().splitlines()
    assert re.fullmatch(rb'seed ready bt-status [1-9][0-9]* 0',lines[0])
    assert lines[1]==b'prompt94 returned'
    assert not any(s.startswith((b'reads95 ',b'scan95 ',b'rear94 ')) for s in lines)
    media=guide=='media96'
    assert sum(s.startswith(b'media95 ') for s in lines)==int(media)
    if media:
        cost=re.fullmatch(rb'media95 149463 ([0-9]+\.[0-9]{1,3})',lines[2])
        assert cost and float(cost[1])>0
        report['prepare_s']=float(cost[1])
    assert lines[2+int(media)].startswith(b'AA90 ready | PC UYVY , WinUSB, DMA, guarded phone, authenticated service')
    assert all(len(s['tuners'])==2 and all(t['present'] and not t['signal']for t in s['tuners'])
               for s in report['steps'])
    tuners=report['steps'][6]['tuners']
    assert all(t['reads'] and t['writes']for t in tuners) and tuners[1]['requests']
    raw=(ROOT/('av95-'+number)/'planes96.json').read_bytes()
    planes=json.loads(raw)
    assert list(planes)==[s['step']for s in report['steps']]
    for s in report['steps']:
        frame=planes[s['step']]
        assert frame['frame']==s['frame'] and frame['native_equals_reference'] is True
        assert len(frame['pixels'])==len(frame['graphics'])==len(corner_pixels())==48
        s.update(black_corners=frame['pixels'].count([0,0,0]),keyed=frame['graphics'].count(frame['key']))
    report['planes_sha256']=sha256(raw).hexdigest()
    return dict(profile=guide,seed=lines[0].decode('ascii'),phone=False,**report)


def compare(control,a,trial,b):
    assert control!=trial and a!=b
    old=receipt(control,a,'returned96')
    new=receipt(trial,b,'media96')
    assert old['seed']==new['seed']
    for x,y in zip(old['steps'],new['steps'],strict=True):
        assert (x['step'],x['expected'])==(y['step'],y['expected'])
    return dict(before=old,after=new,all_bodies_match=not new['mismatch'])


if __name__=='__main__':
    if sys.argv[1:2]==['compare']:
        print(json.dumps(compare(*sys.argv[2:]),indent=2,allow_nan=False))
    else:
        number,guide=sys.argv[1:]
        if guide not in ('returned96','media96'):
            raise ValueError('select PC52 guidance driver')
        observe(number,guide)
