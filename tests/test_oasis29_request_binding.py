"""PC-only: reject a changed MMC request after pre-publication checks."""
from io import BytesIO
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from gd13my_mmio import ReadOnlyHsMmc
from oasis29_interlock import Interlock, START
from oasis27_trace import capture


class Guard:
    def __init__(self, card):
        self.card, self.failed = card, False
        self.prepared = None

    def prepare(self, card, lba, raw):
        if card is not self.card or type(raw) is not bytes:
            raise AssertionError('unbound admission')
        self.prepared = raw

    def complete(self):
        pass


class TestRequestBinding(unittest.TestCase):
    def run_case(self, change):
        card = SimpleNamespace(write_lba=START + 3072, position=508,
                               write_payload=bytearray(512))
        written = []
        class Checkpoint:
            def confirm(self, sector, payload):
                self.received = (sector, payload)
                if change == 'data':
                    card.write_payload[0] ^= 1
                elif change == 'address':
                    card.write_lba += 1
                elif change == 'position':
                    card.position -= 4
                elif change == 'replace':
                    card.write_payload = bytearray(card.write_payload)

        def publish(target, data):
            written.append((target.write_lba, bytes(target.write_payload), data))
            target.write_lba = None

        checkpoint = Checkpoint()
        output = BytesIO()
        with patch.object(Interlock, '__init__', Guard.__init__), \
             patch.object(Interlock, 'prepare', Guard.prepare), \
             patch.object(Interlock, 'complete', Guard.complete), \
             patch.object(ReadOnlyHsMmc, 'write_data', publish):
            capture(output, checkpoint=checkpoint)
            if change:
                with self.assertRaisesRegex(ValueError, 'changed after'):
                    ReadOnlyHsMmc.write_data(card, b'last')
                self.assertEqual(written, [])
                self.assertEqual(output.getvalue(), b'')
            else:
                ReadOnlyHsMmc.write_data(card, b'last')
                self.assertEqual(len(written), 1)
                self.assertEqual(written[0][1], checkpoint.received[1])
                self.assertEqual(len(output.getvalue()), 12 + 512)

    def test_unchanged_request(self):
        self.run_case(None)

    def test_mutations_are_rejected_before_publication(self):
        for change in ('data', 'address', 'position', 'replace'):
            with self.subTest(change=change):
                self.run_case(change)


if __name__ == '__main__':
    unittest.main()
