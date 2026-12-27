"""Reject damaged, incomplete or inconsistent copies. All times synthetic."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from hashlib import sha256
from unittest.mock import patch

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
            self.assertFalse(b.review('AAC',t)['kit_files_verified'])
            c.write_bytes(LOG+b' ')
            with self.assertRaises(ValueError):
                b.review('AAC',t)
            c.write_bytes(LOG)
            (c.parent/'unexpected').touch()
            with self.assertRaises(ValueError):
                b.review('AAC',t)

    def test_two_complete_kits(self):
        base={'aac_decode_bench.exe':b'pc_fixture',b.FILES['AAC']:b'ticket','notice.txt':b'notice'}
        pins={'oasis43/'+k:sha256(v).hexdigest() for k,v in base.items()}
        with TemporaryDirectory() as t, patch.object(b,'references',return_value=pins):
            for sub in 'AB':
                p=Path(t)/sub/'OASIS43'
                p.mkdir(parents=True)
                for k,v in base.items():
                    (p/k).write_bytes(LOG if k==b.FILES['AAC'] else v)
            self.assertTrue(b.review('AAC',t)['kit_files_verified'])
            for name in (*base,'install.a'):
                for sub in 'AB':
                    (Path(t)/sub/'OASIS43'/name).write_bytes(b'ticket')
                with self.assertRaises(ValueError):
                    b.review('AAC',t)
                for sub in 'AB':
                    target=Path(t)/sub/'OASIS43'/name
                    if name in base:
                        target.write_bytes(LOG if name==b.FILES['AAC'] else base[name])
            (p.parent/'install.exe').touch()
            with self.assertRaises(ValueError):
                b.review('AAC',t)

    def test_sw_elapsed_budget(self):
        row=dict(wall_ms=100,free_min=1024,idle_ms=0,heap_peak_sample=4,arena_peak=5,
                 dec=12,uy0=6,uy1=4,rgb0=16,rgb1=12,frames=12)
        data=dict(header=dict(hz=1000),sessions=[dict(summary=row)])
        with patch.object(b,'parse_sw',return_value=data):
            self.assertEqual(b.sw_costs(LOG)['sessions'][0]['decode_plus_conversion_ms']['rgb1'],2)
            row['wall_ms']=1
            with self.assertRaises(ValueError):
                b.sw_costs(LOG)


if __name__=='__main__':
    unittest.main()
