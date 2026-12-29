"""Exercise failures through the actual PC codec DLL with only synthetic packets."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import unittest
from unittest.mock import patch

from test_color92 import OUT
from test_host92 import ArmCodec,BASE,DATA,PLANES,packets


class Lifetime(ArmCodec,unittest.TestCase):
    color=packed=True

    def start(self):
        self.assertEqual(self.call('decoder_open'),0)
        self.assertTrue(self.allocated)
        return self.host.codec

    def submit(self):
        packet=next(iter(packets(31,30,3)))
        self.cpu.mem_write(DATA,packet)
        self.assertEqual(self.call('decoder_step',DATA,len(packet),PLANES),0)
        self.assertEqual(self.call('decoder_pack',OUT,768000,1600),1)

    def test_constructor_does_not_commit_lease_on_error(self):
        with patch('host92_video.Planar',side_effect=ValueError('open failed')):
            self.assertRaisesRegex(ValueError,'open failed',self.call,'decoder_open')
        self.assertIsNone(self.host.owner)
        self.assertIsNone(self.host.codec)
        self.assertEqual(self.host.opens,0)
        self.host.dispose()

    def test_rejection_then_new_owner(self):
        old=self.start()
        self.cpu.mem_write(DATA,b'bad picture')
        self.assertNotEqual(self.call('decoder_step',DATA,11,PLANES),0)
        self.assertEqual(self.call('decoder_close'),0)
        self.assertIsNone(old.codec)
        self.assertTrue(old.failed)
        self.assertFalse(self.allocated)
        self.assertIsNot(self.start(),old)
        self.submit()
        self.assertEqual(self.call('decoder_close'),0)
        self.assertEqual((self.host.opens,self.host.closes,self.host.rejected),(2,2,1))
        self.assertRaises(ValueError,self.host.finish)

    def test_cancel_inflight_terminal_no_rebind(self):
        with self.assertRaisesRegex(RuntimeError,'trial aborted'):
            with ExitStack() as stack:
                stack.callback(self.host.dispose)
                ref=self.start()
                self.submit()
                raise RuntimeError('trial aborted')
        self.assertIsNone(ref.codec)
        self.assertTrue(ref.failed)
        self.assertIsNone(self.host.codec)
        self.assertIsNone(self.host.owner)
        self.assertIsNone(self.host.hook)
        self.assertRaises(RuntimeError,self.host.bind,self.cpu,BASE+self.fixture.anchor)
        self.host.dispose()
        self.assertRaises(ValueError,self.host.finish)

    def test_off_thread_disposal_does_not_revoke(self):
        ref=self.start()
        with ThreadPoolExecutor(1) as pool:
            self.assertRaises(RuntimeError,pool.submit(self.host.dispose).result)
        self.assertIs(self.host.codec,ref)
        self.submit()
        self.assertEqual(self.call('decoder_close'),0)
        self.assertEqual(self.host.finish()['sessions'],1)
        self.host.dispose()
