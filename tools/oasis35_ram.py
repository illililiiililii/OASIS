"""A007 volatile DLL integration on A006 rear journals. Not an OEM install."""
import sys
from hashlib import sha256
from oasis35_package import DEST, PIN, DRIVER, REAR
from oasis30_package import load, app_files
import oasis32_guest as guest

ARCHIVE = ('adfed7b8e7d595b21315789fa09973ffea90b475e4ba9b4c2c41202a7d063ef8',
           '3efb7abaf8b1d2160436f79524b65a4520bc20a2092612e78671a6380674c8f5')


def main(name):
    if not __debug__ or not name.startswith('virtual-utc-'):
        raise ValueError('expected new virtual-utc-* trial with assertions enabled')
    pair = load(DEST/'USB/GD13MY')
    assert tuple(sha256(blob).hexdigest() for blob in pair) == ARCHIVE
    dll, = (data for key,data in app_files(*pair) if key.casefold() == DRIVER)
    assert sha256(dll).hexdigest() == PIN
    seed = guest.seed

    def overlay(image, *args):
        sectors = seed(image,*args)
        image.seek(0)
        bounds = guest.lab.disk_partition_ranges(image.read(512))[0]['lba']
        path = '/Application/NAVI/i30usb.dll'
        with guest.PyFatBytesIOFS(guest.Partition(image,bounds,sectors,True)) as fs:
            assert sha256(fs.readbytes(path)).hexdigest() == REAR[DRIVER]
            with fs.openbin(path,'r+') as f:
                assert f.write(dll) == len(dll)
        with guest.PyFatBytesIOFS(guest.Partition(image,bounds,sectors)) as fs:
            assert fs.readbytes(path) == dll
        return sectors

    guest.seed = overlay
    try:
        guest.run(name, rear=True, active_rear=True, goodbye=True)
    finally:
        guest.seed = seed


if __name__ == '__main__':
    main(sys.argv[1])
