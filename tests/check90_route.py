"""PC-only preflight. Check the full strict build and both private marker states."""
from hashlib import sha256
from check89_live import chain, lab, mount, read_sectors, v, read_files, config, PREF
from oasis90_fast import driver90, enroll


def main():
    if not __debug__ or lab.disk_usage(lab.WORK).free < 10 << 30:
        raise ValueError('PC checks required')
    dll = driver90()
    assert b'CarService' in dll
    assert dll.count(bytes.fromhex('e323cc6dd52d1f2a280360a0e92efa04ab3664dd68fab3dd187f03d663feed6d')) == 1
    for name in ('VID1:', 'VID23.PC', 'Swap58.PC', 'i30-aa-accel.opt'):
        assert name.encode('utf-16le') not in dll
    for name in ('i30sf9.dll', 'i30lc50.dll', 'i30 CE audio route: stock Bluetooth.',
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
            enroll(image, parts, sectors, usb_audio=usb)
            assert sha256(config(image, parts, sectors)).hexdigest() == PREF
            print('overlay verified', 'USB' if usb else 'BT', len(sectors))
        with mount(image, parts, original, 0) as fs:
            assert read_files(fs) == app


if __name__ == '__main__':
    main()
