"""Replay measured AOA timeout notifications at the CE listener. No USB device."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import test_ce_audio_preemption as arm

PROOF = arm.ROOT / 'docs/research/gd13my-hardware-acceleration/oasis91/a011-r13-switch-event.json'
PIN = '347a5528aca570658b0260222146bdf2cff3f3598bc45e7a09f2959e12cb39ef'


def timeouts(build):
    raw = PROOF.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError('need the measured R13 pair')
    rows = json.loads(raw)[build]
    return [events for _, _, delay, events, sent, claimed in rows
            if delay in (3000, 3001) and not sent and not claimed]


def fixture(batches, states):
    # Named enums keep this test independent of USB event and status numbering.
    masks = ['|'.join('(1U << PROJECTION_' + s.upper() + ')' for s in batch) for batch in batches]
    labels = ['I30_USB_' + s for s in ['WAITING', *states]]
    return '{{' + ','.join(masks) + '},{' + ','.join(labels) + ',UINT32_MAX}},\n'


@unittest.skipUnless(arm.CC.is_file(), 'ARM GNU compiler required')
class SwitchListener(unittest.TestCase):
    def replay(self, cases):
        with TemporaryDirectory() as tmp:
            rows = Path(tmp) / 'events.inc'
            rows.write_text(''.join(cases), encoding='ascii')
            arm.AudioPreemption().run_arm('ce_a011_switch_listener.c',
                                          '-I' + tmp, '-DREPLAY_ROWS="events.inc"')

    def test_timeout_and_retry_after_consumption(self):
        for build in ('before', 'after'):
            rows = timeouts(build)
            self.assertEqual(len(rows), 16)
            cases = []
            for events in rows:
                if build == 'before':
                    self.assertEqual(events, ['Switch'])
                    prior = ['CONNECTING']
                else:
                    self.assertIn(events, (['Failure'], ['Switch', 'Failure']))
                    prior = ['CONNECTING', 'VERSION_FAILED'] if len(events) == 2 else ['VERSION_FAILED']
                # The follow-up attach is synthetic. Only the initial events were measured.
                cases.append(fixture([events, ['Switch'], ['Version'], ['Media'], ['Ready'], ['Cancel']],
                                     prior + ['CONNECTING', 'AUTHENTICATING', 'MEDIA', 'RECONNECT']))
            self.replay(cases)

    def test_cancellation_has_priority_even_with_retry_queued(self):
        self.replay([fixture([events + ['Switch', 'Cancel']], []) for events in timeouts('after')])

    def test_delayed_consumer_can_report_old_failure_after_new_media(self):
        # Negative witness, not a success criterion for packaging. The failure
        # and retry are deliberately outstanding together when the waiter wakes.
        self.replay([fixture([events + ['Switch', 'Version', 'Media'], ['Cancel']],
                             ['CONNECTING', 'AUTHENTICATING', 'MEDIA', 'VERSION_FAILED'])
                     for events in timeouts('after')])
