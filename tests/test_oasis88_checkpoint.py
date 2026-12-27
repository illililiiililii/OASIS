"""Reject unverified recovery chains without starting CE."""
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from check88_cycle import HOME,prepared_checkpoint
import json


class TestPrepared(TestCase):
    def test_guard(self):
        cold=HOME/'enhanced88a'/'install-cold'/'writes.bin'
        applied=cold.parent.parent/'install-applied'/'writes.bin'
        chain=[(applied,'a'*64),(cold,'c'*64)]
        ready=dict(marker='01',pin='d'*64)
        proof=json.dumps({'kind':'enhanced','install-applied':dict(pin='a'*64),
                          'install-cold':dict(pin='c'*64),'restore-prepared':ready}).encode()
        with patch.object(Path,'read_bytes',return_value=proof),patch('check88_cycle.check_step') as verify:
            verify.return_value=ready
            for pin in ('','D'*64,'c'*64,'d'*63):
                self.assertRaises(AssertionError,prepared_checkpoint,chain,{}, {},pin)
            self.assertRaises(AssertionError,prepared_checkpoint,
                              [(cold,'a'*64),(applied,'c'*64)],{}, {},'d'*64)
            verify.assert_not_called()
            js,result=prepared_checkpoint(chain,{}, {},'d'*64)
            self.assertEqual(len(chain),2)
            self.assertEqual(len(js),3)
            self.assertEqual(result,ready)
            self.assertEqual(js[-1],(HOME/'enhanced88a/restore-prepared/writes.bin','d'*64))
            verify.return_value=dict(ready,marker=None)
            self.assertRaises(AssertionError,prepared_checkpoint,chain,{}, {},'d'*64)

    def test_import_and_builder_leave_shared_destination_unchanged(self):
        from tempfile import TemporaryDirectory
        import build_ff10
        old=build_ff10.OUT
        import build_sw88
        self.assertEqual(build_ff10.OUT,old)
        with TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            profile=root/'astra41/offline.json'
            profile.parent.mkdir()
            profile.write_bytes(b'{}')
            with patch.object(build_ff10,'WORK',root),patch.object(build_ff10,'compile_test') as call:
                call.side_effect=RuntimeError('compile stub')
                self.assertRaises(RuntimeError,build_sw88.main)
                self.assertEqual(build_ff10.OUT,old)
                self.assertTrue(call.call_args.kwargs['sw88'])
                self.assertEqual(call.call_args.kwargs['strict57'],profile)
                (root/'astra88/sw3').mkdir(parents=True)
                self.assertRaises(ValueError,build_sw88.main)
                call.assert_called_once()
