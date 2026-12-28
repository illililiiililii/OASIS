import unittest
from i30_receiver.wire import encode, Message, ENCRYPTED
from oasis89_wire import Meter


def payload(ch, size):
    return b''.join(encode(Message(ch, ENCRYPTED, 0, bytes(size)), bytes, 256))


class Wire(unittest.TestCase):
    def test_two_fragments_with_backlog_and_following_channel(self):
        w = Meter()
        video, audio = payload(3, 300), payload(4, 40)
        w.queued(3, 0, 80, video, (0, 0))
        w.queued(4, 0, 80+len(video), audio, (1, 1))
        w.consume(80, (2, 2))
        w.consume(8, (3, 4))
        w.consume(len(video)-8+4, (4, 8))
        w.ack(3, (4, 9))
        with self.assertRaises(ValueError):
            w.ack(4, (5, 10))
        w.consume(len(audio)-4, (6, 12))
        w.ack(4, (8, 13))
        first, second = w.snapshot()
        a, b = first['fragments']
        self.assertEqual(a['first'], (3, 4))
        self.assertEqual(a['body_start'], (4, 8))
        self.assertEqual(b['final'], second['fragments'][0]['first'])
        self.assertEqual(second['fragments'][0]['body_start'], (6, 12))
        self.assertNotIn('payload', str(w.snapshot()))

    def test_bad_streams_and_duplicate_ack(self):
        w = Meter()
        raw = payload(3, 120)
        for ch, data in [(6, raw), (3, raw[:-1]), (3, raw+raw), (3, b'')]:
            with self.assertRaises(ValueError):
                w.queued(ch, 0, 0, data, (1, 1))
        w.queued(3, 0, 0, raw, (1, 1))
        for op in (w.snapshot, lambda: w.queued(3, 0, 0, raw, (2, 2)),
                   lambda: w.consume(0, (2, 2)), lambda: w.consume(60, (0, 3))):
            with self.assertRaises(ValueError):
                op()
        w.consume(len(raw), (2, 2))
        w.ack(3, (3, 3))
        with self.assertRaises(ValueError):
            w.ack(3, (3, 3))

    def test_post_video_read_window(self):
        from check89_wire import blocked
        def entry(ch,q,b,e,a):
            return dict(channel=ch,code=0,queued=[1,q*1000000],ack=[1,a*1000000],
                        fragments=[dict(first=[1,b*1000000],final=[1,e*1000000])])
        packets=[entry(3,1,1,3,10),entry(4,2,10,11,12),
                 entry(4,12,15,18,19),entry(3,10,12,14,20)]
        self.assertEqual(blocked(packets,4),dict(wait_ms=11,under_video_ms=8,overlap_count=2,reads_before_ack=1))
        with self.assertRaises(AssertionError):
            blocked(packets+packets,4)
