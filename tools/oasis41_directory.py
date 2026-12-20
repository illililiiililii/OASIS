"""Read-only proof for the one-cluster /Application delta on the .061 bench."""
import json
import sys
from pathlib import Path
from struct import unpack_from

from oasis27_trace import HEADER
from oasis32_view import Partition, PyFatBytesIOFS
from oasis40_cycle import lab, selection


def ordered(folder, changes, directory, fat):
    """Require ordered completion records to reconstruct the exact pinned final journal."""
    trace = folder / 'oem.mmc'
    result = dict(mmc=lab.file_hash(trace))
    actual = {}
    seq = 0
    active = None
    with trace.open('rb') as stream:
        while header := stream.read(HEADER.size):
            n, base, count = HEADER.unpack(header)
            seq += 1
            assert n == seq and 0 < count <= len(changes)
            for sector in range(base, base + count):
                data = stream.read(512)
                assert len(data) == 512 and sector in changes
                actual[sector] = data
                if sector == fat and unpack_from('<I', data, 16)[0] == 322421:
                    result.setdefault('link_observed', seq)
                if sector != directory:
                    continue
                if data[:1] == b'A':
                    assert data[11] == 15 and data[32:43] == b'UCOMH_~1UP '
                    name = (data[1:11] + data[14:26] + data[28:32]).decode('utf-16le')
                    assert name == 'UComH_new.up\x00' and not any(data[64:])
                    result.setdefault('create', seq)
                    result['bytes'] = unpack_from('<I', data, 60)[0]
                    active = data
                elif active and data[0] == data[32] == 0xe5:
                    assert data[1:32] == active[1:32] and data[33:] == active[33:]
                    result.setdefault('delete', seq)
    assert actual == changes and result['create'] < result['delete']
    assert actual[directory][0] == actual[directory][32] == 0xe5
    return result


def inspect(service):
    _, _, manifest, _, run, _ = selection(service)
    docs = Path(__file__).resolve().parents[1] / 'docs/research/gd13my-hardware-acceleration'
    report = json.loads((docs / ('oasis41' if service else 'oasis40') / 'audit.json').read_bytes())
    assert report['package']['manifest'] == manifest and report['folder_delta'] == {'/application': 1}
    assert lab.file_hash(lab.STOCK) == 'a975ae598b23b0d9071b303fe5c323e4fc13816d4a08597c63badb1cfc1aa197'
    with lab.STOCK.open('rb') as image:
        parts = lab.disk_partition_ranges(image.read(512))
        bounds = parts[0]['lba']
        first = bounds[0]
        overlay = {}
        result = {}
        def check(expected):
            part = Partition(image, bounds, overlay)
            with PyFatBytesIOFS(part) as fs:
                fat = fs.fs
                assert (fat.first_data_sector, fat.bpb_header['BPB_RsvdSecCnt']) == (12288, 3072)
                entry = fs._get_dir_entry('/Application')
                assert list(fat.get_cluster_chain(entry.get_cluster())) == expected
                block = fat.read_cluster_contents(4)
                assert len(block) == 512 and all(b not in (0, 0xe5) for b in block[::32])
                if len(expected) == 2:
                    ext = fat.read_cluster_contents(expected[1])
                    assert ext[0] == ext[32] == 0xe5 and not any(ext[64:])
        check([4])
        for side in ('install', 'restore'):
            for step in ('prepared', 'applied', 'cold'):
                folder = run / (side + '-' + step)
                path = folder / 'writes.bin'
                assert lab.file_hash(path) == report[side][step]['journal']
                changes = lab.read_update_journal(path, parts)
                if step == 'applied':
                    result[side] = ordered(folder, changes, first + 12288 + 322421 - 2, first + 3072)
                overlay.update(changes)
                check([4] if side == 'install' and step == 'prepared' else [4, 322421])
        return dict(directory='/Application', original_slots=16, temporary='UComH_new.up',
                    clusters=[4, 322421], extra_bytes=512, **result)


if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([], ['--service']):
        raise ValueError('choose the original A008 or --service, with assertions enabled')
    print(json.dumps(inspect(bool(sys.argv[1:])), indent=2))
