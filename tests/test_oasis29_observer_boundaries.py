"""PC-only negative tests for an already confirmed observer prefix."""
import io
import unittest
from unittest.mock import patch

import oasis29_capture as capture
from oasis29_observer import HEADER, KEY, Observer, digest, recover


class Sink(io.BytesIO):
    def fileno(self):
        return -1


class ObserverBoundaries(unittest.TestCase):
    def test_post_readback_mutation_is_not_a_durable_preimage(self):
        """Expose the PC observer's shared mutable sink limitation, not a fix."""
        base = bytes(3072 * 512) + b'A' * 512
        pin = digest(base)
        with patch.object(capture, 'SIZE', len(base)), patch('oasis29_observer.fsync'):
            sink = Sink()
            observer = Observer(sink, base, pin)
            release = observer.store.release
            def concurrent_change(ticket, extra):
                sink.seek(HEADER.size + KEY.size)
                sink.write(b'X')
                return release(ticket, extra)
            with patch.object(observer.store, 'release', side_effect=concurrent_change):
                observer.confirm(3072, b'Y' * 512)
            self.assertEqual(observer.count, 1)
            with self.assertRaisesRegex(ValueError, 'changed checkpoint'):
                recover(sink.getvalue(), pin, observer.chain)

    def test_failure_after_first_confirmed_record_fails_closed(self):
        base = bytes(3072 * 512) + b'A' * 512 + b'B' * 512
        pin = digest(base)
        for fault in ('flush', 'readback', 'prior-record-read', 'release'):
            with self.subTest(fault=fault), patch.object(capture, 'SIZE', len(base)), \
                    patch('oasis29_observer.fsync'):
                sink = Sink()
                observer = Observer(sink, base, pin)
                observer.confirm(3072, b'Y' * 512)
                prefix, tip, offset = sink.getvalue(), observer.chain, observer.offset
                read = sink.read
                reads = [0]

                def fail_read(size=-1):
                    reads[0] += 1
                    if fault == 'readback' or (fault == 'prior-record-read' and reads[0] == 2):
                        raise OSError('injected read failure')
                    return read(size)

                target = (patch.object(sink, 'flush', side_effect=OSError('injected flush failure'))
                          if fault == 'flush' else
                          patch.object(observer.store, 'release', side_effect=OSError('injected release failure'))
                          if fault == 'release' else patch.object(sink, 'read', side_effect=fail_read))
                with target, self.assertRaises(OSError):
                    # Includes one reused preimage so prior-record reread occurs.
                    observer.confirm(3072, b'Z' * 1024)
                self.assertEqual((observer.chain, observer.offset, observer.count), (tip, offset, 1))
                self.assertEqual(base[3072 * 512:], b'A' * 512 + b'B' * 512)
                self.assertEqual(recover(prefix, pin, tip), KEY.pack(3072) + b'A' * 512)
                with self.assertRaises(ValueError):
                    recover(sink.getvalue(), pin, tip)
                with self.assertRaises(ValueError):
                    observer.confirm(3073, b'W' * 512)


if __name__ == '__main__':
    unittest.main()
