"""Verify the independent desktop overlay without claiming any phone or USB interface."""
from hashlib import sha256
from check89_live import chain, lab, mount, read_sectors, v, read_files, config, PREF
from check89_renderer import install as install_renderer
from build92_host import build
from host92_video import install, PIN, UY_PIN
from oasis90_fast import driver90, enroll


def main(*,why=False,packed=False,prompt=False,carry=False,pressure=False,retry=False,ready=False,navi=False,prime=False,combined=False,ring=False,ahead=False):
    if not __debug__ or lab.disk_usage(lab.WORK).free < 10 << 30:
        raise ValueError('PC checks required')
    fixture = build(color=packed,packed=packed)
    assert sha256(fixture.data).hexdigest() == (UY_PIN if packed else PIN)
    usb = driver90(external=True,why=why,packed=packed,prompt=prompt,carry=carry,pressure=pressure,retry=retry,ready=ready,navi=navi,prime=prime,combined=combined,ring=ring,ahead=ahead)
    assert ('O95 focus navigation.'.encode('utf-16le') in usb) is (navi and not combined)
    assert ('O95 ring waited.'.encode('utf-16le') in usb) is ring
    assert ('O95 focus combined.'.encode('utf-16le') in usb) is combined
    for kind in ('media','fallback','transient'):
        assert (f'O95 focus {kind}.'.encode('utf-16le') in usb) is navi
    assert ('O95 room X.'.encode('utf-16le') in usb) is ready
    assert ('O92 guide 0.'.encode('utf-16le') in usb) is prompt
    assert ('O92 end 0.'.encode('utf-16le') in usb) is why
    for label in ('O61 release','O91 focus granted.','O91 external music, PCM guidance.'):
        assert label.encode('utf-16le') in usb
    journals, app = chain('enhanced')
    with lab.hold(lab.STOCK,lab.MEDIA,journals), lab.MEDIA.open('rb') as m, lab.STOCK.open('rb') as a:
        image = v.AppPartitionOverlay(m,a)
        parts, original = read_sectors(image,journals)
        sectors = original.copy()
        with mount(image,parts,sectors,0) as fs:
            assert read_files(fs) == app
        install_renderer(image,parts,sectors,app,profile=52 if carry else 50)
        enroll(image,parts,sectors,usb_audio=False,external=True,why=why,packed=packed,prompt=prompt,carry=carry,pressure=pressure,retry=retry,ready=ready,navi=navi,prime=prime,combined=combined,ring=ring,ahead=ahead)
        with mount(image,parts,sectors,0) as fs:
            expected = read_files(fs)
            assert fs.readbytes('/Application/NAVI/i30usb.dll') == usb
        install(fixture,image,parts,sectors,color=packed,packed=packed)
        with mount(image,parts,sectors,0) as fs:
            now = read_files(fs)
            assert now.keys() == expected.keys()
            assert [name for name in expected if now[name]!=expected[name]] == ['/application/navi/i30sf9.dll']
            assert fs.readbytes('/Application/NAVI/i30usb.dll') == usb
        with mount(image,parts,sectors,2) as fs:
            assert all(not fs.exists('/i30-aa-'+name+'.opt') for name in ('usb-audio','accel','neon-bgra'))
        assert sha256(config(image,parts,sectors)).hexdigest() == PREF
        with mount(image,parts,original,0) as fs:
            assert read_files(fs) == app
        print('PC52' if carry else 'PC50', 'COW: one codec extent changed, driver, policy, settings and source intact')


if __name__ == '__main__':
    import sys
    if sys.argv[1:]==['ahead']:
        main(why=True,packed=True,prompt=True,carry=True,pressure=True,retry=True,ready=True,navi=True,prime=True,combined=True,ring=True,ahead=True)
    elif sys.argv[1:]==['ring']:
        main(why=True,packed=True,prompt=True,carry=True,pressure=True,retry=True,ready=True,navi=True,prime=True,combined=True,ring=True)
    elif sys.argv[1:]==['combined']:
        main(why=True,packed=True,prompt=True,carry=True,pressure=True,retry=True,ready=True,navi=True,prime=True,combined=True)
    elif sys.argv[1:]==['prime']:
        main(why=True,packed=True,prompt=True,carry=True,pressure=True,retry=True,ready=True,navi=True,prime=True)
    elif sys.argv[1:]==['navi']:
        main(why=True,packed=True,prompt=True,carry=True,pressure=True,retry=True,ready=True,navi=True)
    elif sys.argv[1:]==['ready']:
        main(why=True,packed=True,prompt=True,carry=True,pressure=True,retry=True,ready=True)
    elif sys.argv[1:]==['retry']:
        main(why=True,packed=True,prompt=True,carry=True,pressure=True,retry=True)
    elif sys.argv[1:]==['pressure']:
        main(why=True,packed=True,prompt=True,carry=True,pressure=True)
    elif sys.argv[1:]==['carry']:
        main(why=True,packed=True,prompt=True,carry=True)
    elif sys.argv[1:]==['prompt']:
        main(why=True,packed=True,prompt=True)
    elif len(sys.argv)==1:
        main()
    else:
        raise ValueError('use no arguments, prompt, carry, pressure, retry, ready, navi, prime, combined, ring or ahead')
