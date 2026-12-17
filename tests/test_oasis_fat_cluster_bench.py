from pathlib import Path
import unittest

from oasis_fat_cluster_bench import run

ROOT = Path('D:/i30_2013/GD13MY')


@unittest.skipUnless((ROOT / 'APP.hdr').is_file() and (ROOT / 'BSP.hdr').is_file(),
                     'Requires pinned stock firmware inputs')
class FatClusterBench(unittest.TestCase):
    def test_small_equal_logical_size_geometries(self):
        data = run(ROOT, size=262144, repeats=1)
        by_size = {row['cluster_bytes']: row for row in data['samples']}
        self.assertEqual(by_size[4096]['clusters'], 64)
        self.assertEqual(by_size[32768]['clusters'], 8)
        self.assertEqual(by_size[4096]['extent_bytes'], 262144)
        self.assertEqual(by_size[32768]['extent_bytes'], 262144)
        self.assertEqual([row['status'] for row in data['samples']], [0, 0])
