"""PC-only .061 pinned stock to retained-resource experiment. Never writes a device."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack_from

from audit_gd13my_oem_app import bound_snapshot, disk_partition_ranges, read_update_journal, DISK_START_LBA
from av9_inventory import snapshot
from av10_keep import OEM, TARGET, LAB, hashes, load

STOCK_PIN = '34809b620fb01854991f2ae7592d9307b6b16593856d78b9e04786d460c400ba'
PAIR = ('d1bdb413008bec91bef2a1f1932a17ba6903bf4bc3c2535df21cfd4c904239de',
        '7d418e659d1f06ab10bde6ed0bfd75a3f2034680bc5369fdfd092dbb67a3beea')
JOURNALS = ('4fb70cc90b21a32b87938079ff8a0bc4c8e06c7cef55d8954aa21e4363982b43',
            'f1892408f21c8a91da26f1824582c4846afa396d564f088d7bb121826c58b103')
COLD = '809860bcfaf4d5831d8c294ec152a8caab776fdfc0c3c792ce1468ac24ecc457'
IMAGE = '9a67df9bd7c636897a4ca69274eafba03436b8128f9cabede3ed9e11a602ed5c'
ROOT = LAB/'KEEP-EXPERIMENT-NOT-FOR-USB'


def digest(data):
    return sha256(data).hexdigest()


def check(media, disk, journals):
    original_disk = digest(disk.read_bytes())
    source = bound_snapshot(media, disk, OEM/'GD13MY', [], STOCK_PIN)
    official = {p:bytes.fromhex(h) for p,h in hashes(source.payloads).items()}
    pair = load(ROOT/'archive')
    if tuple(map(digest,pair)) != PAIR:
        raise ValueError('Fixture changed')
    expected = {p:bytes.fromhex(h) for p,h in hashes(pair).items()}
    if len(official)!=119 or len(expected)!=122 or TARGET in expected:
        raise ValueError('Unexpected inventory')
    expected[TARGET] = official[TARGET]
    base = disk.read_bytes()
    volume = bytearray(source.volume)
    if digest(base)!=original_disk or base[2048*512:] != volume or volume[13]!=1:
        raise ValueError('Unexpected base or cluster size')
    parts = disk_partition_ranges(base[:512])
    first,last = parts[0]['lba']
    if first != DISK_START_LBA+2048 or last-first+1!=524288:
        raise ValueError('Unexpected geometry')
    original = snapshot(volume,'initial',official,expected)['resources'][TARGET]
    start = first + unpack_from('<H',volume,14)[0] + 2*unpack_from('<I',volume,36)[0] + original['first']-2
    records = []
    pins = JOURNALS + (COLD,)
    if len(journals) not in (0, len(JOURNALS), len(pins)):
        raise ValueError('Require prepare and apply, optionally the verified cold boot')
    for index,path in enumerate(journals):
        pin = digest(path.read_bytes())
        if pin!=pins[index]:
            raise ValueError('Unrecognized journal or order')
        entries = read_update_journal(path,parts)
        contents = sha256()
        for sector, data in entries.items():
            contents.update(pack('<I', sector))
            contents.update(data)
        if contents.hexdigest()!=pin or digest(path.read_bytes())!=pin:
            raise ValueError('Changed journal')
        count = 0
        for sector,data in entries.items():
            if start <= sector < start+152767:
                raise ValueError('Retained data sector written')
            if first <= sector <= last:
                offset = (sector-first)*512
                volume[offset:offset+512] = data
                count += 1
        records.append(dict(pin=pin,DiskA=count,other=len(entries)-count))
    result = snapshot(volume,'apply' if journals else 'initial',official,expected)
    if result['resources'][TARGET]!=original or not original['contiguous']:
        raise ValueError('Retained chain changed')
    image = base[:2048*512]+bytes(volume)
    if journals and digest(image)!=IMAGE:
        raise ValueError('Unexpected installed image')
    with media.open('rb') as stream:
        mbr = stream.read(512)
    if disk.read_bytes()!=base or mbr!=base[:512]:
        raise ValueError('MBR or disk changed')
    return dict(records=records,retained=original,start=start,image=digest(image),
                members=result['members'],owned=result['owned'],changed=result['differing']),image


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('media',type=Path)
    parser.add_argument('disk',type=Path)
    parser.add_argument('journal',nargs='*',type=Path)
    parser.add_argument('--save-bench',action='store_true')
    args=parser.parse_args()
    report,image=check(args.media,args.disk,args.journal)
    print(json.dumps(report))
    if args.save_bench:
        if len(args.journal)!=2:
            raise ValueError('Require prepare and apply')
        with (LAB/'retained-test-only.img').open('xb') as f:
            f.write(image)
