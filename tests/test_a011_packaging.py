"""Negative checks on the R13 reserve and offline ordering review. No media."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from check_a011_reserve import NAMES, write_new, verify, manifest, CHECKSUMS
from check_a011_restore_order import TARGET, shortlist


class Reserve(TestCase):
    def test_mixing_and_overwrite(self):
        self.assertEqual(len(set(NAMES)),9)
        with TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            files={'APP/APP.hdr':b'header','APP/APP.spd.000':b'payload'}
            for name,b in files.items():write_new(root,name,b)
            write_new(root,CHECKSUMS,manifest(files))
            self.assertEqual(verify(root,files)['files'],2)
            with self.assertRaises(FileExistsError):write_new(root,'APP/APP.hdr',b'changed')
            with self.assertRaises(ValueError):write_new(root,'../outside',b'x')
            write_new(root,'USB/install.ini',b'wrong role')
            with self.assertRaises(ValueError):verify(root,files)

    def test_do_not_transfer_fragmentation_or_eat_reserve(self):
        current={TARGET:12,'bt':1}
        first=dict(baseline=True,runs=current,media=12,tail=[2,7104],budget={'margin':4275})
        second=dict(baseline=False,runs={TARGET:6,'bt':1},media=6,tail=[2,1501],
                    budget={'margin':4275},sequence=['av'],total=7,media_layout=[[2,1501]])
        for diff in (dict(runs={TARGET:6,'bt':2}),dict(budget={'margin':4274}),
                     dict(tail=[2,1500]),dict(short_at='av')):
            self.assertIsNone(shortlist([first,second|diff],current)['best'])
        self.assertEqual(shortlist([first,second],current)['best'],second)
