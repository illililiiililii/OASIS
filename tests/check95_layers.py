"""Compare real PC52 native RGB against the original CE scanout planes after the test."""
from copy import copy
from hashlib import sha256
import json
import sys
from unittest.mock import patch

import check95_av
from check95_av import ROOT
from oasis89_rgb import Native89


def corner_pixels():
    return [(x,y) for y in range(160,232)
            for x in range(64,737)
            if min(y-160,231-y)<5 and min(x-64,736-x)<(5,3,2,1,1)[min(y-160,231-y)]]


def analyze(frame,display,scanout):
    layout,source,video,under,key,planes=scanout
    assert layout[1:3]==(800,480) and len(source)==layout[-1]
    ordered=[(layout,source)]
    if under is not None:
        ordered.append((video,under))
    ordered.extend((info,data) for layer,info,data in planes)
    calls=iter(ordered)
    def memory(address,size):
        span,raw=next(calls)
        assert address==span[0] and size==span[-1]==len(raw)
        return raw
    display._last_scanout=display._last_capture=None
    display._native89=display._snapshot_reader=None
    virtual,plain=display.capture_rgb(memory,lambda a,n:any(a==span[0] and n==len(raw)for span,raw in ordered))
    assert plain==frame and virtual['status']=='captured' and next(calls,None) is None
    assert display._last_scanout==scanout
    def read(plane,spec):
        if plane is None:
            return None
        return [int.from_bytes(plane[i:i+2],'little') for x,y in corner_pixels() for i in [spec[3]*y+2*x]]
    return dict(frame=sha256(frame).hexdigest(),native_equals_reference=True,
                graphics=read(source,layout),background=read(under,video),key=key,
                alpha=display.global_alpha,video_planes=len(planes),
                pixels=[list(frame[i:i+3]) for x,y in corner_pixels() for i in [15+3*(800*y+x)]])


def run(number):
    if not __debug__ or not number.isascii() or not number.isdecimal() or len(corner_pixels())!=48:
        raise ValueError('new isolated trace required')
    draw=Native89.__call__
    captured={}
    current=None
    phases=('am','dmb','position2','dmb-current','fm1-back')
    class Panel(check95_av.Media):
        def enter(self,guest,now):
            nonlocal current
            super().enter(guest,now)
            current=self.row['name']
    def collect(native,display,scanout):
        result=draw(native,display,scanout)
        if current in phases:
            # Detached bytes only. Verification runs after normal shutdown.
            snapshot=copy(display)
            snapshot._last_scanout=snapshot._last_capture=None
            snapshot._native89=snapshot._snapshot_reader=None
            captured[current]=(result[1],snapshot,scanout)
        return result
    with patch.object(Native89,'__call__',collect),patch.object(check95_av,'Media',Panel):
        check95_av.run(number,'rf',media=True)
    folder=ROOT/('av95-'+number)
    rows={r['name']:r for r in json.loads((folder/'record.json').read_bytes())['rows']}
    out={}
    for name in phases:
        result=analyze(*captured[name])
        assert rows[name]['frame']==result['frame'] and rows[name]['updates']
        out[name]=result
        print('layers95',name,result['key'],result['video_planes'],
              sum(v==0 for v in result['graphics']),result['background'] is not None,flush=True)
    with (folder/'layers.json').open('x') as f:
        json.dump(out,f,indent=2)


if __name__=='__main__':
    run(*sys.argv[1:])
