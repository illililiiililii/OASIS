"""Preflight a private, guidance-only WaveOut endpoint build."""
from check105_build import bench,inspect,AudioMonitor,compare_site,ssl,pefile,json


def check():
    if not __debug__:
        raise ValueError('require assertions')
    with bench('guidance117') as (ctx,_,dll):
        assert ctx.verify_mode==ssl.CERT_REQUIRED
        spec=inspect(dll,True)
        print('guidance layout',spec,flush=True)
        monitor=AudioMonitor(dll)
        print('observation',monitor.lr,monitor.marker,flush=True)
        with pefile.PE(data=dll) as image:
            site,_=compare_site(image,external104=True)
        assert spec==dict(bytes=266752,clusters=521,extra=16)
        assert monitor.lr==0x44ec and monitor.marker==21752
        return dict(physical=False,clock=site,driver=spec)


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
