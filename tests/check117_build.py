"""Preflight a private, guidance-only WaveOut endpoint build."""
from check105_build import bench,inspect,AudioMonitor,compare_site,ssl,pefile,json


def check(*,refill=False,deep=False,commit=False,prime=False,scan=False,serial=False,queue=False,nine=False,packet=False,combined=False,lease=False,ten=False,fair=False,recycle=False,look=False,boundary=False,long=False,slice154=False):
    if not __debug__:
        raise ValueError('require assertions')
    profile=('slice154' if slice154 else 'long152' if long else 'boundary151' if boundary else 'look149' if look else 'recycle147' if recycle else 'fair144' if fair else 'ten143' if ten else 'lease141' if lease else 'ninepacket139' if combined else 'packet136' if packet else 'nine135' if nine else 'queue132' if queue else 'serial128' if serial else 'scan127' if scan else 'prime125' if prime else
             'commit123' if commit else 'deep121' if deep else 'refill120' if refill else 'guidance117')
    with bench(profile) as (ctx,_,dll):
        assert ctx.verify_mode==ssl.CERT_REQUIRED
        spec=inspect(dll,True)
        print('guidance layout',spec,flush=True)
        monitor=AudioMonitor(dll)
        print('observation',monitor.lr,monitor.marker,flush=True)
        with pefile.PE(data=dll) as image:
            site,_=compare_site(image,external104=True)
        assert spec==(dict(bytes=268800,clusters=525,extra=20) if fair or recycle or look or slice154 else
                      dict(bytes=268288,clusters=524,extra=19) if lease or ten or boundary or long else
                      dict(bytes=267776,clusters=523,extra=18) if scan or serial or queue or nine or packet or combined else
                      dict(bytes=267264,clusters=522,extra=17) if commit or prime else
                      dict(bytes=266752,clusters=521,extra=16))
        assert monitor.lr==0x44ec and monitor.marker==21752
        return dict(physical=False,clock=site,driver=spec)


if __name__=='__main__':
    import sys
    profiles={'refill120':'refill','deep121':'deep','commit123':'commit','prime125':'prime',
              'scan127':'scan','serial128':'serial','queue132':'queue','nine135':'nine','packet136':'packet','ninepacket139':'combined','lease141':'lease','ten143':'ten','fair144':'fair','recycle147':'recycle','look149':'look','boundary151':'boundary','long152':'long','slice154':'slice154'}
    if sys.argv[1:] and (len(sys.argv)!=2 or sys.argv[1] not in profiles):
        raise ValueError('closed guidance preflight only')
    print(json.dumps(check(**{profiles[p]:True for p in sys.argv[1:]}),indent=2))
