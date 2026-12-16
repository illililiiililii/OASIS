"""OASIS PC negative controls on a disposable reconstruction, never a write timeline."""
from io import BytesIO
from struct import unpack_from
import json
from av9_inventory import PyFatBytesIOFS, snapshot
from oasis26_oem import RUN, ROOT, STOCK, DISK_START_LBA, file_hash, verify_stage, inspect
from verify_gd13my_oem_media import iter_partition_journal


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    verify_stage(ROOT)
    journals = [(RUN/('install-'+stage)/'writes.bin', pin) for stage, pin in [
        ('prepared','8a99dcb6caec5bf901407a4436be82b3089b4031a43fdb22a0b53aad0fb95d64'),
        ('applied','0d3e3e55512ad892a6ac8b9d7522233d395feb4891d0ee23c66214f1a7491409')]]
    good = inspect(journals)
    expected = {p: bytes.fromhex(h) for p,h in json.loads((ROOT/'installed.json').read_bytes()).items()}
    start = DISK_START_LBA + 2048
    data = bytearray(524288*512)
    with STOCK.open('rb') as f:
        f.seek(2048*512)
        assert f.readinto(data) == len(data)
    results = {}

    def reject(name, reason):
        try:
            snapshot(data, 'apply', {}, expected)
        except ValueError as exc:
            if not str(exc).startswith(reason):
                raise
            results[name] = str(exc)
        else:
            raise AssertionError(name)

    def clean():
        check = snapshot(data, 'apply', {}, expected)
        assert check['volume_sha256'] == good['volume_sha256'] and check['members'] == 123

    for index, (journal, pin) in enumerate(journals):
        assert file_hash(journal) == pin
        for lba, raw in iter_partition_journal(journal, start, 0xffffffff):
            if start <= lba < start+524288:
                at = (lba-start)*512
                data[at:at+512] = raw
        assert file_hash(journal) == pin
        if not index:
            reject('prepared_only', 'Incomplete APP')
    clean()
    with PyFatBytesIOFS(BytesIO(data)) as fs:
        path, = (p for p in fs.walk.files('/') if p.casefold() == '/application/navi/i30usb.dll')
        cluster = fs._get_dir_entry(path).get_cluster()
    reserved = unpack_from('<H', data, 14)[0]
    fat = unpack_from('<I', data, 36)[0]
    assert data[13:14] == b'\x01' and data[16] == 2 and cluster >= 2
    for name, pos, reason in [
        ('single_fat', reserved*512 + cluster*4, 'FAT disagreement'),
        ('corrupt_usb_dll', (reserved+2*fat+cluster-2)*512, 'APP content mismatch /application/navi/i30usb.dll')]:
        data[pos] ^= 1
        reject(name, reason)
        data[pos] ^= 1
    clean()
    print(json.dumps(dict(volume=good['volume_sha256'],rejected=results),indent=2))


if __name__ == '__main__':
    main()
