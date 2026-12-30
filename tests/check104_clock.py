"""Preflight the existing observer on the new private external-music driver."""
import json
import ssl
import pefile
from check89_identity import bench
from check89_clockarm import compare_site
from check102_extent import inspect
from oasis50_audio import AudioMonitor


def check():
    if not __debug__:
        raise ValueError('checked private peer only')
    with bench('retire102') as (ctx,_,dll):
        assert ctx.verify_mode==ssl.CERT_REQUIRED
        assert inspect(dll,True)['bytes']==266240
        with pefile.PE(data=dll) as image:
            site,_=compare_site(image,external104=True)
        monitor=AudioMonitor(dll)
        assert monitor.lr==0x44ec
        return dict(physical=False,clock=site,observed=monitor.lr,marker=monitor.marker)


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
