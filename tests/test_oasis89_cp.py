"""PC emulator selectors, translation changes and lifecycle, never device access."""
import unittest
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from struct import pack
from unicorn import Uc, UcError, UC_ARCH_ARM, UC_MODE_ARM, UC_ERR_ARG
from gd13my_arm import cp15,translate
from oasis89_cp import address_registers, SELECTORS, uclib


def put(c,crn,opc2,value):
    c.cpr_write(15,0,crn,0,opc2,0,False,value)


def sequence(c):
    def state():
        return (tuple(cp15(c,*key) for key in SELECTORS),
                translate(c,0x16a5),translate(c,0x80001802))
    result=[state()]
    put(c,2,2,1)
    put(c,2,0,0x4000)
    put(c,2,1,0x8000)
    put(c,3,0,0x55555555)
    put(c,12,0,0x7500)
    put(c,1,0,cp15(c,1)|1)
    result.append(state())
    c.mem_write(0x4000,pack('<I',0x20000c02))
    c.mem_write(0xa000,pack('<I',0x30000c02))
    result.append(state())
    c.mem_write(0x4000,pack('<I',0x21000c02))
    result.append(state())
    put(c,2,0,0xc000)
    put(c,3,0,0xaaaaaaaa)
    result.append(state())
    put(c,2,2,1|16)
    result.append(state())
    put(c,2,2,1|32)
    result.append(state())
    put(c,1,0,cp15(c,1)&~1)
    result.append(state())
    return result


def machine():
    c=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    c.mem_map(0x4000,0xc000)
    return c


class CP15(unittest.TestCase):
    def test_page_replacement_and_base_switch(self):
        reference=sequence(machine())
        self.assertEqual(reference[2][1].physical,0x200016a5)
        self.assertEqual(reference[3][1].physical,0x210016a5)
        self.assertEqual(reference[3][2].physical,0x30001802)
        self.assertIsNone(reference[4][1].physical)
        c=machine()
        with address_registers(c):self.assertEqual(sequence(c),reference)
        self.assertNotIn('cpr_read',vars(c))

    def test_no_extra_queries_and_no_cell_retained(self):
        c=machine()
        with patch.object(uclib,'uc_reg_read',wraps=uclib.uc_reg_read) as trace:
            with address_registers(c):
                self.assertEqual(trace.call_count,0)
                self.assertIsNone(translate(c,0))
                self.assertEqual(trace.call_count,2)  # MMU off: never read TTBR
                old=c.cpr_read
                self.assertRaises(ValueError,address_registers(c).__enter__)
                with ThreadPoolExecutor(1) as pool:
                    self.assertRaises(RuntimeError,pool.submit(cp15,c,1).result)
        self.assertRaises(RuntimeError,old,15,0,1,0,0,0,False)

    def test_reentry_and_native_error(self):
        c=machine()
        with patch.object(uclib,'uc_reg_read',return_value=UC_ERR_ARG) as read:
            with address_registers(c):
                self.assertRaises(UcError,cp15,c,2)
                read.side_effect=lambda *_:cp15(c,1)
                self.assertRaises(RuntimeError,cp15,c,2)
        self.assertEqual(cp15(c,2),0)

    def test_other_engine_unchanged_and_original_api_used_for_other_selectors(self):
        a,b=machine(),machine()
        with address_registers(a):
            put(a,2,0,0x4000)
            self.assertEqual(cp15(a,2),0x4000)
            self.assertEqual(cp15(b,2),0)
            self.assertEqual(cp15(a,0),cp15(b,0))
            self.assertRaises(AssertionError,a.cpr_read,16,0,1,0,0,0,False)
