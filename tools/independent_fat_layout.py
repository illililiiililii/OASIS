"""Read-only independent FAT32 chain inventory for disposable image snapshots."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import time
from pyfatfs.PyFatFS import PyFatFS


def inspect(path):
    start = time.perf_counter()
    cpu = time.process_time()
    digest = sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(block)
        f.seek(1048576)
        boot = f.read(512)
        sector, per_cluster, reserved, copies = struct.unpack_from('<HBHB', boot, 11)
        total, fat_sectors = struct.unpack_from('<II', boot, 32)
        if sector != 512 or copies != 2 or not per_cluster or not fat_sectors:
            raise ValueError('unexpected FAT32 geometry')
        capacity = (total - reserved - copies * fat_sectors) // per_cluster
        f.seek(1048576 + reserved * sector)
        table = f.read(fat_sectors * sector)
        mirror = f.read(fat_sectors * sector)
        if len(table) != fat_sectors * sector or table != mirror:
            raise ValueError('FAT copies differ or short read')
    def walk(head):
        seen, chain = set(), []
        while True:
            if head < 2 or head >= capacity + 2 or head in seen:
                raise ValueError(f'invalid or cyclic chain at {head}')
            seen.add(head)
            chain.append(head)
            value = struct.unpack_from('<I', table, head * 4)[0] & 0x0fffffff
            if value >= 0x0ffffff8:
                return chain
            head = value
    rows = []
    target = '/application/av/rbmedia_lit.gcf'
    with PyFatFS(str(path), read_only=True, offset=1048576) as fs:
        for name in sorted(fs.walk.files('/')):
            entry = fs._get_dir_entry(name)
            size, head = entry.filesize, entry.get_cluster()
            chain = walk(head) if head else []
            breaks = [[i, a, b] for i, (a, b) in enumerate(zip(chain, chain[1:]), 1) if b != a + 1]
            row = {'path': name, 'size': size, 'head': head, 'clusters': len(chain),
                   'required_clusters': (size + sector * per_cluster - 1) // (sector * per_cluster),
                   'breaks': len(breaks), 'transitions': breaks}
            if name.casefold() == target:
                row['sha256'] = sha256(fs.readbytes(name)).hexdigest()
            rows.append(row)
    return {'image_sha256': digest.hexdigest(), 'sector_bytes': sector,
            'cluster_bytes': sector * per_cluster, 'fat_equal': True,
            'data_clusters': capacity, 'files': rows,
            'host_wall_s': time.perf_counter() - start, 'host_cpu_s': time.process_time() - cpu}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('images', nargs='+', type=Path)
    p.add_argument('--output', required=True, type=Path)
    args = p.parse_args()
    result = {image.name: inspect(image) for image in args.images}
    with args.output.open('x', encoding='utf-8') as out:
        json.dump(result, out, indent=2)
        out.write('\n')


if __name__ == '__main__':
    main()
