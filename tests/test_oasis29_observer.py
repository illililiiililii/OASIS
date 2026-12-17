"""OASIS checkpoint decoder and storage failure controls."""
import io
import unittest
from unittest.mock import patch
import oasis29_capture as cap
from oasis29_observer import Observer, recover, HEADER, digest, KEY


class Sink(io.BytesIO):
    def fileno(self):
        return -1


class TestObserver(unittest.TestCase):
    def setUp(self):
        base = bytes(3072*512)+b'A'*512+b'B'*512
        size = patch.object(cap,'SIZE',len(base))
        size.start()
        self.addCleanup(size.stop)
        self.pin = digest(base)
        self.stream = Sink()
        self.journal = Observer(self.stream,base,self.pin)

    @patch('oasis29_observer.fsync')
    def test_order(self, sync):
        self.journal.confirm(3073,b'Z'*512)
        first = self.stream.getvalue()
        self.journal.confirm(3072,b'Y'*1024)
        second = self.stream.getvalue()[len(first):]
        tip = self.journal.chain
        self.assertEqual(sync.call_count,2)
        self.assertEqual(recover(first+second,self.pin,tip),
                        KEY.pack(3072)+b'A'*512+KEY.pack(3073)+b'B'*512)
        for raw in (b'',first,second,second+first,first+second[:20],
                    first+second+second,first+second[:-1],first+second[:-1]+bytes([second[-1]^1])):
            with self.assertRaises(ValueError):
                recover(raw,self.pin,tip)
        with self.assertRaises(ValueError):
            recover(first+second,bytes(32),tip)

    def test_missing_reordered_duplicate(self):
        sector = KEY.pack(3072)+bytes(512)
        other = KEY.pack(3073)+bytes(512)
        for delta in (b'',sector,sector+sector,other+sector,sector+other+sector):
            body = HEADER.pack(1,3072,2,len(delta),bytes(32))+delta
            tip = digest(self.pin+body)
            with self.assertRaises(ValueError):
                recover(body+tip,self.pin,tip)

    @patch('oasis29_observer.fsync')
    def test_missing_or_invalid_external_hashes_fail_before_journal_processing(self, _):
        self.journal.confirm(3072, b'Y' * 512)
        raw = self.stream.getvalue()
        tip = self.journal.chain
        for invalid in (None, b'', bytes(31), bytes(33), bytearray(self.pin), self.pin.hex()):
            with self.subTest(invalid_type=type(invalid), value=invalid):
                with patch('oasis29_observer.digest') as journal_digest:
                    with self.assertRaisesRegex(ValueError, 'baseline hash'):
                        recover(raw, invalid, tip)
                    with self.assertRaisesRegex(ValueError, 'transaction tip'):
                        recover(raw, self.pin, invalid)
                    journal_digest.assert_not_called()

    @patch('oasis29_observer.fsync')
    def test_unconfirmed_tip_is_rejected_before_preimages_are_decoded(self, _):
        self.journal.confirm(3072, b'Y' * 512)
        confirmed_tip = self.journal.chain
        self.journal.confirm(3073, b'Z' * 512)
        raw = self.stream.getvalue()
        with patch('oasis29_observer.digest') as journal_digest:
            with self.assertRaisesRegex(ValueError, 'transaction tip'):
                recover(raw, self.pin, confirmed_tip)
            journal_digest.assert_not_called()

    @patch('oasis29_observer.fsync')
    def test_matching_tip_does_not_skip_validation_of_first_record(self, _):
        self.journal.confirm(3072, b'Y' * 512)
        self.journal.confirm(3073, b'Z' * 512)
        raw = bytearray(self.stream.getvalue())
        raw[HEADER.size + KEY.size] ^= 1
        with self.assertRaisesRegex(ValueError, 'changed checkpoint'):
            recover(bytes(raw), self.pin, self.journal.chain)

    @patch('oasis29_observer.fsync')
    def test_changed_readback(self, _):
        with patch.object(self.stream,'read',return_value=b'x'),self.assertRaises(OSError):
            self.journal.confirm(3072,bytes(512))
        self.assertEqual(self.journal.count,0)
        with self.assertRaises(ValueError):
            self.journal.confirm(3072,bytes(512))

    def test_short_write(self):
        with patch.object(self.stream,'write',return_value=5),self.assertRaises(OSError):
            self.journal.confirm(3072,bytes(512))
        self.assertEqual(self.journal.chain,self.pin)
        self.assertEqual(self.journal.offset,0)

    @patch('oasis29_observer.fsync')
    def test_changed_origin(self, _):
        self.journal.confirm(3072,b'Y'*1024)
        tip=self.journal.chain
        self.stream.seek(HEADER.size+4)
        self.stream.write(b'X')
        with self.assertRaisesRegex(OSError,'first preimage'):
            self.journal.confirm(3073,b'Z'*512)
        self.assertEqual(self.journal.chain,tip)
        self.assertEqual(self.journal.count,1)
        with self.assertRaises(ValueError):
            self.journal.confirm(3072,b'V'*512)
