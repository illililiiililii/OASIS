"""OASIS private volatile test, authenticated burst DLL on A007. No USB."""
import sys
from hashlib import sha256
import oasis32_guest as guest
from oasis35_package import PIN

def main(name, pcm_window=False):
    if not __debug__ or not name.startswith("virtual-burst-"):
        raise ValueError("Use assertions and a fresh virtual-burst-* folder")
    if pcm_window:
        from oasis37_pcm import AFTER
        folder,pin = "pcm41-worker", AFTER
    else:
        folder,pin = "burst39-worker","c5aecaf4c4cb93513859a905728bdc09abd64aa456376825cd1c0c5070f47a78"
    dll=(guest.lab.WORK/"astra35"/folder/"i30usb.dll").read_bytes()
    assert sha256(dll).hexdigest()==pin
    seed = guest.seed

    def overlay(image, *args):
        sectors = seed(image,*args)
        image.seek(0)
        bounds = guest.lab.disk_partition_ranges(image.read(512))[0]['lba']
        path = '/Application/NAVI/i30usb.dll'
        with guest.PyFatBytesIOFS(guest.Partition(image,bounds,sectors,True)) as fs:
            assert sha256(fs.readbytes(path)).hexdigest() == PIN
            with fs.openbin(path,'r+') as f:
                assert f.write(dll) == len(dll)
        with guest.PyFatBytesIOFS(guest.Partition(image,bounds,sectors)) as fs:
            assert fs.readbytes(path) == dll
        return sectors

    guest.seed = overlay
    try:
        guest.run(name, blocks=4, utc=True, active_rear=True, goodbye=True)
    finally:
        guest.seed = seed


if __name__ == '__main__':
    if sys.argv[2:] not in ([], ["--pcm-window"]):
        raise ValueError("unexpected options")
    main(sys.argv[1], bool(sys.argv[2:]))
