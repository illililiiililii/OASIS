"""Compile the optional operator overlay in a fresh PC workspace. No device I/O."""
from hashlib import sha256
from shutil import disk_usage

import build_sw88


def main(*,carry=False,pressure=False,retry=False,ready=False,navi=False,prime=False,combined=False,ring=False,ahead=False,returned=False,drain=False,route=False):
    work=build_sw88.b.WORK
    if not __debug__ or disk_usage(work).free<11<<30:
        raise ValueError('PC checks required')
    build_sw88.main(_bt90=True,_external91=True,_why92=True,_packed92=True,_prompt92=True,_carry93=carry,_pressure94=pressure,_retry94=retry,_ready95=ready,_navi95=navi,_prime95=prime,_combined95=combined,_ring95=ring,_ahead96=ahead,_returned96=returned,_drain96=drain,_route96=route)
    file=work/'astra90'/('route96' if route else 'drain96' if drain else 'returned96' if returned else 'ahead96' if ahead else 'ring95' if ring else 'combined95' if combined else 'prime95' if prime else 'navi95' if navi else 'ready95' if ready else 'retry94' if retry else 'pressure94' if pressure else 'carry93' if carry else 'prompt92')/'stream23/isolated-field-diagnostic-batch/i30usb.dll'
    assert file.resolve()==file
    data=file.read_bytes()
    for marker in ('O92 guide 0.', 'O92 end 0.', 'O91 external music, PCM guidance.', 'O61 release'):
        assert marker.encode('utf-16le') in data
    assert ('O95 room X.'.encode('utf-16le') in data) is ready
    assert ('O95 ring waited.'.encode('utf-16le') in data) is ring
    assert ('O95 focus combined.'.encode('utf-16le') in data) is combined
    assert ('O95 focus navigation.'.encode('utf-16le') in data) is (navi and not combined)
    for tag in ('transient','fallback','media'):
        assert (('O95 focus '+tag+'.').encode('utf-16le') in data) is navi
    for path in ('MusicBT','MusicUSB','MusicBT.GuideUSB'):
        assert (('OASIS.96.'+path+'\0').encode('utf-16le') in data) is route
    print('PC route' if route else 'PC drain' if drain else 'PC returned' if returned else 'PC ahead' if ahead else 'PC ring wait' if ring else 'PC combined focus' if combined else 'PC prompt prime' if prime else 'PC navigation focus' if navi else 'PC ready' if ready else 'PC retry' if retry else 'PC pressure' if pressure else 'PC carry' if carry else 'PC prompt',len(data),sha256(data).hexdigest())


if __name__=='__main__':
    import sys
    choices=('carry','pressure','retry','ready','navi','prime','combined','ring','ahead','returned','drain','route')
    if len(sys.argv)>2 or len(sys.argv)==2 and sys.argv[1] not in choices:
        raise ValueError('expected a single PC prompt trial')
    selected=choices.index(sys.argv[1])+1 if len(sys.argv)==2 else 0
    main(**dict.fromkeys(choices[:selected],True))
