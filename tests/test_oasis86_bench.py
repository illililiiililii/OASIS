"""Reject damaged, incomplete or inconsistent copies. All times synthetic."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import oasis86_bench as b


LOG=b"""OASIS43 aac_decode_bench NEW
BEGIN aac_decode_bench tick=1001
install.a_absent tick=1002
AAC86 scalar fixed 48000 stereo hz=1000 frames=96 bytes=62123 free=100663296
BEFORE_RAW tick=1004
RAW ticks=960 worst=10 over=0 heap_peak=773520 free_min=100663296 PCM_OK
STOP_OK tick=2001
BEFORE_ADTS tick=2002
ADTS ticks=960 worst=10 over=0 heap_peak=773520 free_min=100663296 PCM_OK
STOP_OK tick=2999
RELEASE_OK tick=3000
END OK tick=3001
""".replace(b'\n',b'\r\n')


class TestLogs(unittest.TestCase):
    def test_denials(self):
        self.assertEqual(b.aac(LOG)['RAW']['mean_ms'],10)
        for key,replacement in [(b'PCM_OK',b'FAIL'),(b'ADTS ticks',b'RAW ticks'),
                (b'RELEASE_OK',b''),(b'3000',b'1'),(b'960',b'1'),
                (b'2001',b'1050'),(b'773520',b'4194305'),(b'over=0',b'over=97'),
                (b'over=0',b'over=1'),(b'END OK',b'END PARTIAL'),(b'hz=1000',b'hz=0'),
                (b'62123',b'62124'),(b'\r\n',b'\n')]:
            with self.subTest(key=key),self.assertRaises(ValueError):
                b.aac(LOG.replace(key,replacement,1))
        for bad in (LOG+LOG,LOG[:-1],LOG+b'\r\n',LOG+b'\0'):
            with self.assertRaises(ValueError):
                b.aac(bad)

    def test_copies(self):
        with TemporaryDirectory() as t:
            a,c=[Path(t)/n/b.FILES['AAC'] for n in ('A','B')]
            for path in (a,c):
                path.parent.mkdir()
                path.write_bytes(LOG)
            self.assertEqual(b.review('AAC',t)['installation'],'HOLD')
            c.write_bytes(LOG+b' ')
            with self.assertRaises(ValueError):
                b.review('AAC',t)
            c.write_bytes(LOG)
            (c.parent/'unexpected').touch()
            with self.assertRaises(ValueError):
                b.review('AAC',t)


if __name__=='__main__':
    unittest.main()
