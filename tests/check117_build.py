"""Preflight a private, guidance-only WaveOut endpoint build."""
from check105_build import bench,inspect,AudioMonitor,compare_site,ssl,pefile,json


def check(*,refill=False,deep=False,commit=False,prime=False,scan=False):
    if not __debug__:
        raise ValueError('require assertions')
    with bench('scan127' if scan else 'prime125' if prime else 'commit123' if commit else 'deep121' if deep else 'refill120' if refill else 'guidance117') as (ctx,_,dll):
        assert ctx.verify_mode==ssl.CERT_REQUIRED
        spec=inspect(dll,True)
        print('guidance layout',spec,flush=True)
        monitor=AudioMonitor(dll)
        print('observation',monitor.lr,monitor.marker,flush=True)
        with pefile.PE(data=dll) as image:
            site,_=compare_site(image,external104=True)
        assert spec==(dict(bytes=267776,clusters=523,extra=18) if scan else
                      dict(bytes=267264,clusters=522,extra=17) if commit else
                      dict(bytes=266752,clusters=521,extra=16))
        assert monitor.lr==0x44ec and monitor.marker==21752
        return dict(physical=False,clock=site,driver=spec)


if __name__=='__main__':
    import sys
    if sys.argv[1:] not in ([],['refill120'],['deep121'],['commit123'],['prime125'],['scan127']):
        raise ValueError('closed guidance preflight only')
    print(json.dumps(check(refill=bool(sys.argv[1:]),deep=sys.argv[1:]==['deep121'],commit=sys.argv[1:] in (['commit123'],['prime125'],['scan127']),prime=sys.argv[1:]==['prime125'],scan=sys.argv[1:]==['scan127']),indent=2))
