"""PC emulator selectors, translation changes and lifecycle, never device access."""
import sys
import unittest
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from struct import pack
from unicorn import Uc, UcError, UC_ARCH_ARM, UC_MODE_ARM, UC_ERR_ARG
from gd13my_arm import cp15,translate
from oasis89_cp import address_registers, scalar_registers, scalar_writes, SELECTORS, uclib
from unicorn.arm_const import UC_ARM_REG_CPSR as PSR, UC_ARM_REG_SPSR as SPSR, UC_ARM_REG_PC as PC
from gd13my_arm import RM,exception_entry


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


class Scalars(unittest.TestCase):
    def snapshot(self,c):
        def show():return tuple(map(c.reg_read,(*RM,PSR,SPSR,PC)))
        c.reg_write(PSR,0x20000113)
        for r in RM:c.reg_write(r,0xffffffff-r)
        c.reg_write(PC,0x4104)
        initial=show()
        exception_entry(c,c.reg_read(PSR),0x4104,vector_offset=0x18,mode=0x12,
                        return_offset=4,mask_async=True)
        irq=show()
        resume=c.reg_read(RM[-1])-4
        c.reg_write(PSR,c.reg_read(SPSR))
        c.reg_write(PC,resume)
        return initial,irq,show()

    def test_real_interrupt_and_return(self):
        expected=self.snapshot(machine())
        self.assertEqual(expected[0],expected[-1])
        self.assertNotEqual(expected[0],expected[1])
        c=machine()
        with scalar_registers(c):
            self.assertEqual(self.snapshot(c),expected)
            self.assertEqual(cp15(c,1),cp15(machine(),1))
            self.assertRaises(ValueError,scalar_registers(c).__enter__)
            old=c.reg_read
            with ThreadPoolExecutor(1) as pool:
                self.assertRaises(RuntimeError,pool.submit(old,PSR).result)
        self.assertNotIn('reg_read',vars(c))
        self.assertRaises(RuntimeError,old,PSR)

    @unittest.skipUnless(sys.platform=='win32' and sys.maxsize>2**32,'Win64 experiment')
    def test_short_reads_snapshot_and_isolation(self):
        c=machine()
        expected=self.snapshot(machine())
        original=uclib.uc_reg_read
        with scalar_registers(c,short_reads=True):
            self.assertIs(uclib.uc_reg_read,original)
            self.assertEqual(self.snapshot(c),expected)
            self.assertEqual(sequence(machine()),sequence(c))
            read=c.reg_read
            with ThreadPoolExecutor(1) as pool:
                self.assertRaises(RuntimeError,pool.submit(read,PSR).result)
        self.assertRaises(RuntimeError,read,PSR)
        self.assertNotIn('reg_read',vars(c))

    def test_reuse_write_calls_and_lifetime(self):
        c=machine()
        with patch.object(uclib,'uc_reg_write',wraps=uclib.uc_reg_write) as native:
            with scalar_writes(c):
                writer=c.reg_write
                self.assertRaises(ValueError,scalar_writes(c).__enter__)
                self.assertEqual(native.call_count,0)
                for v in (3,3,-1,1<<32,2**70+42):
                    writer(RM[3],v)
                    self.assertEqual(c.reg_read(RM[3]),v & 0xffffffff)
                self.assertEqual(native.call_count,5)
                native.return_value=UC_ERR_ARG
                self.assertRaises(UcError,writer,RM[1],3)
                native.side_effect=lambda *_:writer(RM[1],4)
                self.assertRaises(RuntimeError,writer,RM[1],3)
                with ThreadPoolExecutor(1) as pool:
                    self.assertRaises(RuntimeError,pool.submit(writer,RM[2],42).result)
        self.assertNotIn('reg_write',vars(c))
        self.assertRaises(RuntimeError,writer,RM[2],3)

    def test_writes_through_irq_and_translation(self):
        for readers in (False,True):
            from contextlib import ExitStack
            original=machine()
            c=machine()
            with ExitStack() as stack:
                if readers:
                    stack.enter_context(address_registers(c))
                    stack.enter_context(scalar_registers(c))
                stack.enter_context(scalar_writes(c))
                self.assertEqual(self.snapshot(original),self.snapshot(c))
                self.assertEqual(sequence(original),sequence(c))
                for v in (-1,0,2**64+1,True):
                    original.reg_write(RM[5],v)
                    c.reg_write(RM[5],v)
                    self.assertEqual(original.reg_read(RM[5]),c.reg_read(RM[5]))

    def test_scalar_read_count_and_errors(self):
        c=machine()
        with patch.object(uclib,'uc_reg_read',wraps=uclib.uc_reg_read) as native:
            with scalar_registers(c):
                self.assertEqual(native.call_count,0)
                for n in (0x13,0x93,0x93,0x13):
                    c.reg_write(PSR,n)
                    self.assertEqual(c.reg_read(PSR),n)
                self.assertEqual(native.call_count,4)
                native.return_value=UC_ERR_ARG
                self.assertRaises(UcError,c.reg_read,PSR)
                native.side_effect=lambda *_:c.reg_read(PSR)
                self.assertRaises(RuntimeError,c.reg_read,PSR)
        self.assertEqual(c.reg_read(PSR),0x13)
