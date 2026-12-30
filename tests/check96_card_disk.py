"""Mount a private PC54 or PC55 guest overlay and recheck all application files without booting."""
from hashlib import sha256
from unittest.mock import patch
from check89_guest import bench,chain,lab,v,overlay,mount,read_files,read_sectors,config,PREF
from check96_route_session import CARD,renderer


def check(*,next_connection=False,trace=False,panel=False):
    if panel:
        from check103_panel import PANEL as candidate
        assert next_connection and not trace
        profile=57
    elif trace:
        from check100_trace import TRACE as candidate
        profile=56
        assert next_connection
    elif next_connection:
        from check96_route_session import NEXT as candidate
        profile=55
    else:
        profile,candidate=54,CARD
    if not __debug__ or lab.disk_usage(lab.WORK).free<11<<30:
        raise ValueError('private overlay and checks required')
    js,app=chain('enhanced')
    with (bench('route96') as (_,files,dll), lab.hold(lab.STOCK,lab.MEDIA,js),
          lab.MEDIA.open('rb') as m, lab.STOCK.open('rb') as a,
          patch.dict(renderer.PROFILES,{profile:candidate})):
        image=v.AppPartitionOverlay(m,a)
        parts,before=read_sectors(image,js)
        sectors,proof=overlay(image,js,app,files,dll,renderer=profile)
        assert proof['trial']==candidate[1] and proof['extra_sectors']==8 and proof['physical'] is False
        assert sha256(config(image,parts,sectors)).hexdigest()==PREF
        expected=app|{renderer.NAV:bytes.fromhex(candidate[1]),'/application/navi/i30usb.dll':sha256(dll).digest()}
        for k,data in files.items():
            expected['/application/navi/'+k.lower()]=sha256(data).digest()
        with mount(image,parts,sectors,0) as fs:
            assert read_files(fs)==expected
        with mount(image,parts,before,0) as fs:
            assert read_files(fs)==app
        print(f'private PC{profile} only',len(app),len(expected),len(dll),'settings unchanged, original unchanged')


if __name__=='__main__':
    check()
