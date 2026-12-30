"""Check both audio preferences on independent RAM views of the same PC56 image."""
from hashlib import sha256
import json
import ssl
from unittest.mock import patch

from check89_guest import bench,chain,lab,v,overlay,mount,read_files,read_sectors,config,PREF
from check100_trace import TRACE,renderer
from check102_extent import inspect


def run():
    if not __debug__ or lab.disk_usage(lab.WORK).free<14<<30:
        raise ValueError('isolated PC56 only')
    js,app=chain('enhanced')
    result={}
    marker='/i30-aa-usb-audio.opt'
    with (bench('retire102') as (ctx,files,dll), lab.hold(lab.STOCK,lab.MEDIA,js),
          lab.MEDIA.open('rb') as m, lab.STOCK.open('rb') as a,
          patch.dict(renderer.PROFILES,{56:TRACE})):
        assert ctx.verify_mode==ssl.CERT_REQUIRED
        expected=app|{renderer.NAV:bytes.fromhex(TRACE[1]),'/application/navi/i30usb.dll':sha256(dll).digest()}
        for k,data in files.items():
            expected['/application/navi/'+k.lower()]=sha256(data).digest()
        for mode in ('bt','usb'):
            m.seek(0)
            a.seek(0)
            image=v.AppPartitionOverlay(m,a)
            parts,before=read_sectors(image,js)
            with mount(image,parts,before,2) as fs:
                settings=read_files(fs)
            sectors,proof=overlay(image,js,app,files,dll,renderer=56,pressure102=mode)
            assert proof['trial']==TRACE[1] and proof['extra_sectors']==8 and proof['physical'] is False
            assert sha256(config(image,parts,sectors)).hexdigest()==PREF
            with mount(image,parts,sectors,0) as fs:
                assert read_files(fs)==expected
            wanted=settings.copy()
            if mode=='bt':
                wanted.pop(marker,None)
            else:
                wanted[marker]=sha256(b'').digest()
            with mount(image,parts,sectors,2) as fs:
                assert fs.exists(marker)==fs.isfile(marker)==(mode=='usb')
                assert read_files(fs)==wanted
            with mount(image,parts,before,0) as fs:
                assert read_files(fs)==app
            with mount(image,parts,before,2) as fs:
                assert read_files(fs)==settings
            result[mode]=dict(settings=len(wanted),marker=mode=='usb',files=len(expected),original=len(app))
            del sectors,before,image
    return dict(physical=False,booted=False,driver=inspect(dll,True),preferences=result)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
