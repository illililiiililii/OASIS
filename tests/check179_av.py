"""Verify the opaque .061 notice with the camera-first layout, twice in one PC52 boot."""
from hashlib import sha256
import json
import sys
from unittest.mock import patch

from PIL import ImageChops

import oasis90_drive as drive
from check178_dmb import apply,MEDIA95,PINS,BODY,KEYS
from check95_layer_report import read,RGB565,corner_pixels
from check96_operator import ROOT,observe,receipt


def run(n):
    prepare=drive.prepare_rear
    applied=[]
    def private(image,parts,sectors,app,phone,*,media=False):
        assert media and not applied and phone.phone is None and not phone.request.is_set()
        result,_=prepare(image,parts,sectors,app,phone,media=media)
        candidate,files=apply(image,parts,result,MEDIA95)
        applied.append(PINS[MEDIA95])
        return candidate,files
    with patch.object(drive,'prepare_rear',private):
        observe(n,'media96')
    assert applied==[PINS[MEDIA95]]
    with (ROOT/('av95-'+n)/'notice179.json').open('x') as f:
        json.dump(dict(resource=applied[0],phone=False,body=BODY),f)


def audit(n,stem):
    reference=receipt('10','j','media96')
    report=receipt(n,stem,'media96')
    folder=ROOT/('av95-'+n)
    original=json.loads((folder/'notice179.json').read_bytes())
    assert original==dict(resource=PINS[MEDIA95],phone=False,body=BODY)
    assert report['mismatch']==['dmb','dmb-current']  # both differ from the historic see-through art
    planes=json.loads((folder/'planes96.json').read_bytes())
    changed={}
    for prior,current in zip(reference['steps'],report['steps'],strict=True):
        name=current['step']
        assert prior['step']==name and current['changes'] and not current['same_frame_as_prior']
        im=read(n,name)
        if name not in ('dmb','dmb-current'):
            assert current['actual']==current['expected']
            continue
        assert sha256(im.crop((0,80,800,480)).tobytes()).hexdigest()==BODY
        delta=ImageChops.difference(im,read(10,name)).crop((0,80,800,480))
        diff={(i%800,i//800+80) for i,p in enumerate(delta.get_flattened_data()) if p!=(0,0,0)}
        assert diff==set(corner_pixels())
        row=planes[name]
        assert not row['video_planes'] and not set(row['graphics']).intersection(KEYS+(row['key'],))
        assert [list(RGB565[k]) for k in row['graphics']]==row['pixels']
        changed[name]=dict(pixels=len(diff),underlay_visible=0,black=current['black_corners'],
                           body=BODY,frame=current['frame'])
    assert planes['dmb']['pixels']==planes['dmb-current']['pixels']
    return dict(**original,reference='av95-10',profile=report['profile'],ready_s=report['ready_s'],
                legacy_mismatch=report['mismatch'],accepted_bodies=len(report['steps']),
                planes=report['planes_sha256'],notices=changed,rf_signal=False,
                underlay_changed=planes['dmb']['background']!=planes['dmb-current']['background'])


if __name__=='__main__':
    n,*args=sys.argv[1:]
    if not __debug__ or not n.startswith('179') or not n.isascii() or not n.isdecimal():
        raise ValueError('dedicated 179 test required')
    if not args:
        run(n)
    else:
        stem,=args
        print(json.dumps(audit(n,stem),indent=2))
