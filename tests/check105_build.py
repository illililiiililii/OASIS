"""Private external-music guest build. No installation or handset."""
import json
import ssl
import pefile
from check89_identity import bench
from check89_clockarm import compare_site
from check102_extent import inspect
from oasis50_audio import AudioMonitor


def check(profile='worker105'):
    if not __debug__:
        raise ValueError('assertions required')
    if profile not in ('worker105','packed106'):
        raise ValueError('dedicated virtual guest only')
    with bench(profile) as (ctx,_,dll):
        assert ctx.verify_mode==ssl.CERT_REQUIRED
        spec=inspect(dll,True)
        assert spec==(dict(bytes=266752,clusters=521,extra=16) if profile=='worker105'
                      else dict(bytes=267264,clusters=522,extra=17))
        monitor=AudioMonitor(dll)
        assert monitor.lr==0x44ec and monitor.marker==21752
        with pefile.PE(data=dll) as image:
            site,_=compare_site(image,external104=True)
        return dict(physical=False,clock=site,driver=spec)


if __name__=='__main__':
    import sys
    print(json.dumps(check(*sys.argv[1:]),indent=2))
