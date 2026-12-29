"""PC-only ARM fault register differential checks."""
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from unicorn import UcError, UC_ERR_ARG
from gd13my_arm import DATA_ABORT, PREFETCH_ABORT
from oasis92_fault import fault_registers, fault_writes, uclib
from test_oasis89_cp import machine, put, cp15, sequence
from test_oasis89_snap import run


class Registers(unittest.TestCase):
    def test_events_and_cutoff(self):
        import test_oasis89_snap as trial
        for fault in (DATA_ABORT, PREFETCH_ABORT):
            for change in (True, False):
                reference = run(fault, False, change=change)
                cpu = machine()
                with fault_writes(cpu), patch.object(trial, 'Uc', return_value=cpu):
                    self.assertEqual(run(fault, True, change=change), reference)

    def test_reads_and_fallback(self):
        cpu, baseline = machine(), machine()
        with fault_writes(cpu):
            self.assertEqual(sequence(cpu), sequence(baseline))
            for key in ((6,0),(6,2),(5,1),(5,0)):
                for value in (1,0xffffffff,0,0x81234000):
                    for dev in (cpu,baseline):
                        put(dev,*key,value)
                    self.assertEqual(cp15(cpu,*key), cp15(baseline,*key))
            cpu.cpr_write(15,0,5,0,0,0,False,value=5)
            self.assertEqual(cp15(cpu,5),5)

    def test_lifetime(self):
        cpu = machine()
        observer = SimpleNamespace(snapshots=None)
        guest = SimpleNamespace(cpu=cpu, guest_exceptions=observer)
        with fault_registers(guest):
            self.assertIsNotNone(observer.snapshots)
            writer = cpu.cpr_write
            with self.assertRaises(ValueError), fault_registers(guest):
                pass
            with ThreadPoolExecutor(1) as pool:
                self.assertRaises(RuntimeError, pool.submit(put,cpu,5,1,5).result)
        self.assertIsNone(observer.snapshots)
        self.assertNotIn('cpr_write', vars(cpu))
        self.assertRaises(RuntimeError, writer,15,0,5,0,0,0,False,5)

    def test_reentry_error_and_exact_order(self):
        cpu = machine()
        with patch.object(uclib,'uc_reg_write',return_value=UC_ERR_ARG) as write:
            with fault_writes(cpu):
                self.assertRaises(UcError, put,cpu,5,1,5)
                write.side_effect = lambda *_: put(cpu,5,1,5)
                self.assertRaises(RuntimeError, put,cpu,5,0,0x805)
        visited = []
        original = uclib.uc_reg_write

        def trace(engine, register, ptr):
            cell = ptr._obj
            visited.append((cell.crn, cell.opc2, cell.val))
            return original(engine,register,ptr)

        cases = [(5,0,0x805),(6,0,0x90000000),(5,1,5),(6,2,0xffffffff)]
        with patch.object(uclib,'uc_reg_write',trace), fault_writes(cpu):
            for row in cases:
                put(cpu,*row)
        self.assertEqual(visited,cases)
