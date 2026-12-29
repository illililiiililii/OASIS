"""PC-only differential CPU checks. No CE I/O, USB or device code."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import ctypes as c
from itertools import product
import unittest
from unittest.mock import patch

from unicorn import UC_ERR_ARG, UcError
from gd13my_arm import RM, cp15, exception_entry
from test_oasis89_cp import machine, put
from entry92_pc import BINARY, vector_entry, ROUTES, WORDS, uclib
from oasis89_cp import address_registers, scalar_registers, scalar_writes


def invoke(cpu,route,status,pc):
    v,m,r,a = route
    return exception_entry(cpu,status,pc,vector_offset=v,mode=m,return_offset=r,mask_async=a)


def step(cpu,route,flags,status,pc):
    control = cp15(cpu,1) & ~0x42002000
    put(cpu,1,0,control|flags)
    put(cpu,12,0,0x8400)
    cpu.reg_write(WORDS[0],status)
    cpu.reg_write(WORDS[2],0x4768)
    cpu.reg_write(WORDS[3],pc|(int(bool(status&32))))
    before = tuple(map(cpu.reg_read,RM+WORDS))
    target = invoke(cpu,route,cpu.reg_read(WORDS[0]),pc)
    after = tuple(map(cpu.reg_read,RM+WORDS))
    resume = (cpu.reg_read(WORDS[2])-route[2])&0xffffffff
    cpu.reg_write(WORDS[0],cpu.reg_read(WORDS[1]))
    cpu.reg_write(WORDS[3],resume|int(bool(status&32)))
    return target,before,after,tuple(map(cpu.reg_read,RM+WORDS))


@unittest.skipUnless(BINARY.is_file(),'local Win64 entry build required')
class Entry(unittest.TestCase):
    def test_differential_banks_and_return(self):
        a,b=machine(),machine()
        with ExitStack() as stack:
            stack.enter_context(vector_entry(b))
            for helper in address_registers,scalar_registers,scalar_writes:
                stack.enter_context(helper(b))
            for params in product(ROUTES,[0,0x2000,0x40000000,0x2000000,0x42002000],
                                  [0x60000113,0x80000030,0x13],[0x4100,0xfffffffc]):
                control=step(a,*params)
                self.assertEqual(step(b,*params),control)
                self.assertEqual(control[1],control[3])
        self.assertNotIn('_entry92',vars(b))

    def test_owner_scope_and_fallback(self):
        a,b=machine(),machine()
        with vector_entry(a) as adapter:
            self.assertIsNone(adapter(a,0,0,9,0x13,8,False))
            self.assertIsNone(adapter(a,0,-1,*ROUTES[0]))
            self.assertRaises(RuntimeError,adapter,b,0,0,*ROUTES[0])
            with ThreadPoolExecutor(max_workers=1) as pool:
                self.assertRaises(RuntimeError,pool.submit(adapter,a,0,0,*ROUTES[0]).result)
            with self.assertRaises(ValueError):
                with vector_entry(a):
                    pass
        self.assertRaises(RuntimeError,adapter,a,0,0,*ROUTES[0])

    def test_no_retry_or_later_writes_on_failure(self):
        proto=c.CFUNCTYPE(c.c_int,c.c_void_p,c.c_int,c.c_void_p)
        a=machine()
        reads,writes=[],[]
        @proto
        def read(engine,reg,p):
            reads.append(reg)
            return UC_ERR_ARG if len(reads)==fail else 0
        @proto
        def write(engine,reg,p):
            writes.append(reg)
            return UC_ERR_ARG if len(reads)+len(writes)==fail else 0
        with patch.object(uclib,'uc_reg_read',read), patch.object(uclib,'uc_reg_write',write),vector_entry(a):
            for fail in range(1,7):
                reads.clear()
                writes.clear()
                with self.assertRaises(UcError) as error:
                    invoke(a,ROUTES[-1],0x13,0x4104)
                self.assertEqual(error.exception.errno,UC_ERR_ARG)
                self.assertEqual(reads,[139]*min(fail,2))
                self.assertEqual(writes,list(WORDS[:max(0,fail-2)]))
