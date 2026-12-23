"""Inspect all slots in each private resource, including shared captions."""

import unittest
from hashlib import sha256
from pathlib import Path
from struct import unpack_from

import oasis66_av as ui
from oasis66_av import av, source_bitmap

ROOT = Path(__file__).resolve().parents[1]


class Guard(unittest.TestCase):
    def test_unpinned(self):
        with self.assertRaises(ValueError):
            ui.render(b"unknown", b"unknown")


@unittest.skipUnless(
    (ROOT / "build/native-capsules-release/app/GD13MY").is_dir(),
    "local resources required",
)
class Preview(unittest.TestCase):
    def test_all_slots(self):
        media, phone = ui.source_pair()
        a, b = ui.render(media, phone)
        self.assertEqual(
            sha256(a).hexdigest(),
            "71a3aa1d475c0ff8c0f56c34cc7c9ff36ec49c7775a69628a6fc819269515e7f",
        )
        self.assertEqual(
            sha256(b).hexdigest(),
            "5bb9218fdae814751c1f94806f7482134c09311da2837694646da8a0272112be",
        )
        av62, _ = av.render(media)
        for before, after, allowed in (
            (av62, a, {*ui.LIST, *ui.SCAN}),
            (phone, b, {*ui.CALL, *ui.SHARED}),
        ):
            index, count, start, _ = av.base.index_layout(before)
            cursor = 0
            changed = set()
            # Unchanged non-bitmap entries and metadata are included in the
            # byte-for-byte gaps between reviewed ranges (also before and after).
            offsets = {
                n: unpack_from("<I", before, index + 20 * n + 16)[0]
                for n in range(count)
            }
            for n in sorted(allowed, key=offsets.__getitem__):
                first, last, w, h, pitch = av.base.bitmap_layout(
                    before, start + unpack_from("<I", before, index + 20 * n + 16)[0]
                )
                self.assertEqual(last - first, h * pitch * 2)
                self.assertGreaterEqual(first, cursor)
                self.assertTrue(before[cursor:first] == after[cursor:first])
                cursor = last
                if before[first:last] == after[first:last]:
                    continue
                self.assertIn(n, allowed)
                changed.add(n)
                old = memoryview(before)[first:last].cast("H")
                new = memoryview(after)[first:last].cast("H")
                self.assertFalse(
                    any(
                        x != y and (i % pitch >= w or x in av.KEYS or y in av.KEYS)
                        for i, (x, y) in enumerate(zip(old, new, strict=True))
                    )
                )
            self.assertEqual(allowed, changed)
            self.assertEqual(before[cursor:], after[cursor:])
            print(
                "reviewed",
                len(after),
                "changed sectors",
                sum(
                    after[i : i + 512] != before[i : i + 512]
                    for i in range(0, len(after), 512)
                ),
            )
        for dst, src in ui.SHARED.items():
            self.assertEqual(
                source_bitmap(b, dst).tobytes(), source_bitmap(a, src).tobytes()
            )
        empty, scan, result = (
            source_bitmap(blob, num).tobytes()
            for blob, num in [(media, 520), (media, 521), (a, 521)]
        )
        self.assertFalse(
            any(
                scan[i : i + 3] != result[i : i + 3]
                for i in range(0, len(scan), 3)
                if empty[i : i + 3] != scan[i : i + 3]
            )
        )
        old, new = (source_bitmap(blob, 252).tobytes() for blob in [phone, b])
        self.assertFalse(
            any(
                old[i : i + 3] != new[i : i + 3]
                for i in range(0, len(old), 3)
                if old[i] >= 65
            )
        )
