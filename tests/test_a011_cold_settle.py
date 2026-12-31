"""A menu signal and matching FATs do not by themselves close a repeat boot."""
from collections import Counter
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from hashlib import sha256

import check_a011_cold_settle as gate


class Close(TestCase):
    def setUp(self):
        self.card=SimpleNamespace(first_backing_error=None,write_lba=None,write_payload=b'',
                                  write_outcomes=Counter(started=10,completed=10))
        self.marks={'menu_event':80,'menu_rendered':100}

    def sample(self,delay):
        return gate.checkpoint(self.card,self.marks,100+delay)

    def test_wait_for_guest_writes_and_independent_readback(self):
        with patch.object(gate,'disk3',return_value=b'data'),patch.object(gate,'settings',return_value=520):
            self.assertFalse(self.sample(0))
            self.assertFalse(self.sample(gate.QUIET-1))
            self.card.write_outcomes['started']+=1
            self.assertFalse(self.sample(gate.QUIET))
            self.card.write_outcomes['completed']+=1
            self.assertFalse(self.sample(gate.QUIET+1))
            self.assertTrue(self.sample(2*gate.QUIET+1))
        gate.validate(self.marks,sha256(b'data').hexdigest())
        with self.assertRaises(ValueError):gate.validate(self.marks,'bad')
        with self.assertRaises(ValueError):gate.validate(self.marks|dict(settings_confirmed=101))

    def test_invalid_snapshot_alone_never_closes(self):
        with patch.object(gate,'disk3',return_value=b'bad'),patch.object(gate,'settings',side_effect=ValueError('chain')):
            self.assertFalse(self.sample(0))
            self.assertFalse(self.sample(gate.BOUND))
            with self.assertRaises(ValueError):self.sample(gate.BOUND+1)
        self.assertEqual(self.marks['settings_observations'][0]['error'],'chain')

    def test_recovery_requires_new_writes(self):
        with patch.object(gate,'disk3',return_value=b'data'),patch.object(gate,'settings',side_effect=[ValueError('chain'),520,520]):
            self.assertFalse(self.sample(0))
            self.assertFalse(self.sample(gate.QUIET))
            self.card.write_outcomes.update(started=1,completed=1)
            self.assertFalse(self.sample(gate.QUIET+10))
            self.assertTrue(self.sample(2*gate.QUIET+10))
        gate.validate(self.marks)

    def test_reject_errors_or_unobserved_change(self):
        with patch.object(gate,'disk3',side_effect=[b'a',b'b']),patch.object(gate,'settings',return_value=520):
            self.assertFalse(self.sample(0))
            with self.assertRaises(ValueError):self.sample(gate.QUIET)
        self.card.first_backing_error='invalid'
        with self.assertRaises(ValueError):self.sample(1)
        self.card.first_backing_error=None
        self.card.write_outcomes['protected']=1
        with self.assertRaises(ValueError):self.sample(1)
