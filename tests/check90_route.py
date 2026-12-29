"""PC-only preflight. Check the full strict build and both private marker states."""
from hashlib import sha256
from check89_live import chain, lab, mount, read_sectors, v, read_files, config, PREF
from oasis90_fast import driver90, enroll


def main(idle=False, external=False):
    if not __debug__ or lab.disk_usage(lab.WORK).free < 10 << 30:
        raise ValueError('PC checks required')
    dll = driver90(idle=idle, external=external)
    assert ('O62 quiet ping'.encode('utf-16le') in dll) == idle
    assert b'CarService' in dll
    for text in ('O91 external music, PCM guidance.', 'O91 focus denied.', 'O91 focus granted.'):
        assert (text.encode('utf-16le') in dll) == external
    assert dll.count(bytes.fromhex('e323cc6dd52d1f2a280360a0e92efa04ab3664dd68fab3dd187f03d663feed6d')) == 1
    for name in ('VID1:', 'VID23.PC', 'Swap58.PC', 'i30-aa-accel.opt'):
        assert name.encode('utf-16le') not in dll
    for name in ('O61 release', 'F58 D frame', 'OASIS authenticated GOODBYE reply.',
                 'i30sf9.dll', 'i30lc50.dll', 'i30 CE audio route: stock Bluetooth.',
                 'i30 CE audio route: Android Auto USB.'):
        assert name.encode('utf-16le') in dll
    journals, app = chain('enhanced')
    with lab.hold(lab.STOCK, lab.MEDIA, journals), lab.MEDIA.open('rb') as m, lab.STOCK.open('rb') as a:
        image = v.AppPartitionOverlay(m, a)
        parts, original = read_sectors(image, journals)
        with mount(image, parts, original, 0) as fs:
            assert read_files(fs) == app
        for usb in (False, True):
            sectors = original.copy()
            enroll(image, parts, sectors, usb_audio=usb, idle=idle, external=external)
            with mount(image, parts, sectors, 0) as fs:
                after = read_files(fs)
                assert set(after)-set(app) == {'/application/navi/i30-aare-client.pem',
                                               '/application/navi/i30-aare-client-key.pem'}
                assert [name for name in app if app[name] != after[name]] == ['/application/navi/i30usb.dll']
            assert sha256(config(image, parts, sectors)).hexdigest() == PREF
            print('overlay verified', 'USB' if usb else 'BT', len(sectors))
        with mount(image, parts, original, 0) as fs:
            assert read_files(fs) == app


if __name__ == '__main__':
    main()
    main(idle=True)
