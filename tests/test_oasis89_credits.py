"""Synthetic ACK transcript. A matching grand total cannot cover a lost credit."""
import unittest
from check89_closed import credits, check_periods


def packet_log():
    entries = []
    def event(ch, code, value, direction='tx'):
        entries.append([len(entries), direction, ch, code, value])
    event(0, 19, '08061000', 'rx')
    for ch in (3, 6, 4):
        event(ch, 0x8001, 4)
    for ch, sid, count, length in ((4, 36, 33, 112), (6, 45, 12, 648),
                                   (4, 37, 33, 112), (3, 35, 42, 776)):
        if sid == 37:
            event(ch, 0x8001, 4)
        for i in range(-1 if sid == 36 else 0, count):
            event(ch, 1 if i < 0 else 0, 2 if i < 0 else length)
            event(ch, 0x8004, bytes([8, sid, 16, 1]).hex(), 'rx')
        if ch != 3:
            event(ch, 0x8002, 0)
    event(0, 16, '', 'rx')
    return entries


class Ledger(unittest.TestCase):
    def test_only_complete_resampler_epochs(self):
        raw = [128, 4096, 0]
        data = dict(dma_periods=raw, dma_media_bytes=4*sum(raw), guest_bytes=4*sum(raw),
                    queued_bytes=0, virtual_radio_selected=False)
        frames = sum(n*160//147 for n in raw)
        self.assertEqual(check_periods(data, frames), sum(raw)*160//147-frames)
        with self.assertRaises(AssertionError):
            check_periods(data, frames - 1)
        for key in ('queued_bytes', 'dma_guidance_bytes', 'reset_discard_bytes', 'virtual_radio_selected'):
            with self.assertRaises(AssertionError):
                check_periods(data | {key: 1}, frames)

    def test_routing(self):
        data = credits(packet_log(), [104] * 33)
        self.assertEqual(data[37]['units'], 33)
        self.assertLess(data[36]['stop'], data[37]['first'])

    def test_reject_cross_session_lost_duplicate_and_late(self):
        for i, field, value in ((5, 4, '08251001'), (4, 3, 0), (6, 4, 111),
                                (7, 0, 2), (9, 4, '08241002'), (8, 3, 1)):
            with self.subTest(i=i):
                j = packet_log()
                j[i][field] = value
                with self.assertRaises(AssertionError):
                    credits(j, [104] * 33)
        j = packet_log()
        j[7][1:] = j[8][1:]
        with self.assertRaises(AssertionError):
            credits(j, [104] * 33)
        j = packet_log()
        del j[7]
        with self.assertRaises(AssertionError):
            credits(j, [104] * 33)
