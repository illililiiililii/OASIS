"""Use live desktop register adapters together on ARM, including the exception cutoff."""
from contextlib import ExitStack
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from entry92_pc import vector_entry,BINARY
from oasis89_cp import address_registers,scalar_registers,scalar_writes
from oasis92_fault import fault_registers
from oasis92_walk import Walk,BINARY as READER
import test_walk92 as sample


@unittest.skipUnless(BINARY.is_file() and READER.is_file(),'isolated Win64 exception helpers required')
class Combined(unittest.TestCase):
    def test_event_registers_and_repeat_boundaries(self):
        create=sample.GuestExceptions
        for trap in (sample.DATA_ABORT,sample.PREFETCH_ABORT):
            for varying in (False,True):
                expected=sample.deliver(False,trap,varying)
                seen=[]
                def install(cpu,enabled):
                    guest=SimpleNamespace(cpu=cpu,guest_exceptions=create(cpu,enabled))
                    stack.enter_context(vector_entry(cpu))
                    observer=stack.enter_context(fault_registers(guest,observer=lambda core: Walk(core,compare=True)))
                    for helper in address_registers,scalar_registers,scalar_writes:
                        stack.enter_context(helper(cpu))
                    seen.append((guest,observer))
                    return guest.guest_exceptions
                with ExitStack() as stack,patch.object(sample,'GuestExceptions',install):
                    self.assertEqual(expected,sample.deliver(False,trap,varying))
                (guest,observer),=seen
                self.assertEqual(observer.checked,len(expected[0]))
                self.assertIsNone(guest.guest_exceptions.snapshots)
                for field in ('_entry92','cpr_read','cpr_write','reg_read','reg_write'):
                    self.assertNotIn(field,vars(guest.cpu))
