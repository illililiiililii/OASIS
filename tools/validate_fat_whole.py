"""Test the pinned OEM audit end-to-end on a synthetic FAT32 volume only."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import types
from struct import unpack_from, pack_into
from unittest.mock import patch


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--astra-repo', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--av-resource', action='store_true', help='Exercise the optional AV contiguous gate')
    args = p.parse_args()
    sys.path.insert(0, str(args.astra_repo / 'tools'))
    source = subprocess.check_output(['git', '-C', str(args.astra_repo), 'show',
                                      'fe25087:tools/audit_gd13my_oem_app.py'])
    audit = types.ModuleType('pinned_audit')
    exec(compile(source, 'fe25087:tools/audit_gd13my_oem_app.py', 'exec'), audit.__dict__)
    from pyfatfs.PyFat import PyFat
    from pyfatfs.PyFatFS import PyFatFS
    import psutil
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        image = root / 'synthetic.img'
        image.touch()
        fat = PyFat()
        fat.mkfs(str(image), PyFat.FAT_TYPE_FAT32, size=40 * 1024 * 1024)
        fat.close()
        with PyFatFS(str(image)) as fs:
            filename = '/Application/Av/RBMedia_lit.gcf' if args.av_resource else '/A.BIN'
            if args.av_resource:
                fs.makedirs('/Application/Av')
            fs.writebytes(filename, b'A')
            head = fs._get_dir_entry(filename).get_cluster()
        original = bytearray(image.read_bytes())
        sector, reserved = unpack_from('<H', original, 11)[0], unpack_from('<H', original, 14)[0]
        fat_sectors = unpack_from('<I', original, 36)[0]
        table = reserved * sector
        spare = next(i for i in range(3, fat_sectors * sector // 4)
                     if i != head and unpack_from('<I', original, table + i * 4)[0] == 0)
        overlong = bytearray(original)
        for offset in (table, table + fat_sectors * sector):
            pack_into('<I', overlong, offset + head * 4, spare)
            pack_into('<I', overlong, offset + spare * 4, 0x0fffffff)
        (root/'media').write_bytes(bytes(512))
        (root/'disk').write_bytes(bytes(512))
        observed = []
        class Overlay(BytesIO):
            payload = b''
            def __init__(self, *_): super().__init__(self.payload)
        def altered(value, both=True):
            data = bytearray(original)
            for offset in ((table, table + fat_sectors * sector) if both else (table,)):
                pack_into('<I', data, offset + head * 4, value)
            return data
        with patch.object(audit, 'ARCHIVE_NAMES', ()), \
             patch.object(audit, 'app_files', lambda *_: [(filename, b'A')]), \
             patch.object(audit, 'DISK_START_LBA', 2048), \
             patch.object(audit, 'disk_partition_ranges', lambda _: [{'index': 0, 'lba': (2048, 2048 + len(original)//512 - 1)}]), \
             patch.object(audit, 'AppPartitionOverlay', Overlay):
            cases = [('normal', original), ('extra_cluster', overlong),
                     ('cycle', altered(head)), ('outside_fat', altered(0x00fffffe)),
                     ('fat_mirror_disagreement', altered(0x00fffffe, False))]
            for name, content in cases:
                Overlay.payload = content
                before, cpu = time.perf_counter(), time.process_time()
                try:
                    result = audit.audit(root/'media', root/'disk', root, [], check_av=args.av_resource)
                    observed.append({'case': name, 'accepted': True, 'owned_clusters': result['owned_clusters'],
                                     'av_layout': result.get('av_layout')})
                except Exception as exc:
                    observed.append({'case': name, 'accepted': False, 'error': f'{type(exc).__name__}: {exc}'})
                info = psutil.Process().memory_info()
                observed[-1].update(wall_ms=(time.perf_counter()-before)*1000,
                                    cpu_ms=(time.process_time()-cpu)*1000,
                                    rss_bytes=info.rss, process_peak_working_set_bytes=getattr(info, 'peak_wset', None))
            external = bytearray(original)
            class ChangedAfterSnapshot(BytesIO):
                def __init__(self, *_): super().__init__(external)
                def read(self, *args):
                    result = super().read(*args)
                    external[table + head * 4] ^= 1
                    return result
            with patch.object(audit, 'AppPartitionOverlay', ChangedAfterSnapshot):
                try:
                    audit.audit(root/'media', root/'disk', root, [], check_av=args.av_resource)
                    observed.append({'case': 'source_changed_after_snapshot', 'accepted': True,
                                     'source_changed': external != original})
                except Exception as exc:
                    observed.append({'case': 'source_changed_after_snapshot', 'accepted': False,
                                     'error': f'{type(exc).__name__}: {exc}'})
        result = {'synthetic_only': True, 'file_size': 1, 'head': head, 'extra_cluster': spare,
                  'cases': observed}
        with args.output.open('x', encoding='utf-8') as out:
            json.dump(result, out, indent=2)
            out.write('\n')


if __name__ == '__main__':
    main()
