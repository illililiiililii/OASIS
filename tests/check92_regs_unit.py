"""Check the optional local extension in its own process, never in the normal suite."""
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from check92_regs import registers,load
from test_oasis89_cp import machine,Scalars,sequence,PSR,PC,RM
from unicorn import UcError,UC_ERR_ARG
from unicorn.arm_const import UC_ARM_REG_CP_REG


class Adapter(unittest.TestCase):
    def test_interrupt_and_lifetime(self):
        cpu=machine()
        expected=Scalars().snapshot(machine())
        with registers(cpu):
            self.assertEqual(Scalars().snapshot(cpu),expected)
            self.assertEqual(sequence(machine()),sequence(cpu))
            self.assertRaises(ValueError,registers(cpu).__enter__)
            old=cpu.reg_read
            with ThreadPoolExecutor(1) as pool:
                self.assertRaises(RuntimeError,pool.submit(old,PSR).result)
        self.assertNotIn('reg_read',vars(cpu))
        self.assertRaises(RuntimeError,old,PSR)

    def test_reads_always_fresh(self):
        cpu=machine()
        with registers(cpu):
            for reg in (*RM,PC):
                for value in (0,0xfffffffc,0x80000000,4,4):
                    cpu.reg_write(reg,value)
                    self.assertEqual(cpu.reg_read(reg),value)
        self.assertRaises(ValueError,load().read,cpu,UC_ARM_REG_CP_REG)

    def test_failure_and_recursion(self):
        cpu=machine()
        with patch('check92_regs.load',return_value=SimpleNamespace(read=lambda *_:-UC_ERR_ARG)):
            with registers(cpu):
                self.assertRaises(UcError,cpu.reg_read,PC)
        with patch('check92_regs.load',return_value=SimpleNamespace(read=lambda cpu,r:cpu.reg_read(r))):
            with registers(cpu):
                self.assertRaises(RuntimeError,cpu.reg_read,PSR)


if __name__=='__main__':
    unittest.main()
