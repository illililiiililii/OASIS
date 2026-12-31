"""No partial software profile and no fallback to an unbound identity."""
import unittest

from build_ce_usb import build


class IsolatedWorker(unittest.TestCase):
    flags=dict(dev49=True,audio50='focus57',device_route_status=True,prompt_gap=True,
               ordered_return=True,directdraw_output=True)

    def test_partial_profiles(self):
        for flag in self.flags:
            with self.subTest(flag=flag),self.assertRaisesRegex(ValueError,'complete isolated'):
                build(None,None,_pc_a010_sw=True,**(self.flags|{flag:False}))

    def test_fragments_require_idle_and_binding(self):
        with self.assertRaisesRegex(ValueError,'isolated split worker'):
            build(None,None,_pc_packet196=True,**self.flags)
        with self.assertRaisesRegex(ValueError,'Split guidance requires'):
            build(None,None,_pc_packet196=True,_pc_idle191=True,_pc_split190=True,**self.flags)
        with self.assertRaisesRegex(ValueError,'standard device TLS'):
            build(None,None,_pc_packet196=True,_pc_idle191=True,_pc_split190=True,
                  _pc_a010_sw=True,device_identity='unused',device_build=True,
                  bearssl_source='unused',local_mtls_test=True,**self.flags)

    def test_reserve_requires_base_four_and_split_packet(self):
        for packet,four in [(False,False),(True,False),(False,True)]:
            with self.subTest(packet=packet,four=four),self.assertRaisesRegex(ValueError,'Route reserve'):
                build(None,None,_pc_reserve205=True,_pc_packet196=packet,playback_four=four,**self.flags)
        with self.assertRaisesRegex(ValueError,'isolated split worker'):
            build(None,None,_pc_reserve205=True,_pc_packet196=True,playback_four=True,**self.flags)

    def test_cadence_requires_reserve_and_burst(self):
        for reserve,burst in [(True,False),(False,True),(False,False)]:
            with self.assertRaisesRegex(ValueError,'Fragment cadence'):
                build(None,None,_pc_cadence206=True,_pc_reserve205=reserve,media_burst=burst,**self.flags)

    def test_idle_requires_split(self):
        with self.assertRaisesRegex(ValueError,'Guide idle release'):
            build(None,None,_pc_a010_sw=True,_pc_idle191=True,**self.flags)

    def test_split_requires_a010_worker(self):
        with self.assertRaisesRegex(ValueError,'Split guidance requires'):
            build(None,None,_pc_split190=True,**self.flags)

    def test_strict_identity(self):
        with self.assertRaisesRegex(ValueError,'strict dev49'):
            build(None,None,_pc_a010_sw=True,media_rejoin=True,**self.flags)

    def test_no_test_tls(self):
        for name in ('local_mtls_test','custom_peer_validation'):
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,'standard device TLS'):
                build(None,None,_pc_a010_sw=True,device_identity='unused',device_build=True,
                      bearssl_source='unused',**self.flags,**{name:True})
