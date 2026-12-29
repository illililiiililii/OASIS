"""Compare code callbacks and the guest block clock, including foreign code."""
from struct import pack
from unittest import TestCase
from unittest.mock import Mock

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_BLOCK, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_PC
from gd13my_software_gl import THUNK
from oasis92_thunks import install

FIRST=0x29c234
ROWS=[(FIRST+16*i,10+i,THUNK+pack('<I',4*i)) for i in range(53)]
ADD=pack('<I',0xe2800001)


def bind(cpu,handler,compact,rows=ROWS):
    if compact:
        install(cpu,handler,rows)
    else:
        for pc,num,data in rows:
            cpu.hook_add(UC_HOOK_CODE,handler,(num,data),begin=pc,end=pc)


def run(compact,jump):
    cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(FIRST&~4095,4096)
    start=FIRST-4
    end=ROWS[-1][0]+20
    code=(ADD+b''.join(s for _,_,s in ROWS)+ADD if jump else ADD*((end-start)//4))
    cpu.mem_write(start,code)
    calls=[]
    blocks=[]
    def receive(engine,pc,size,target):
        calls.append((pc,size,target))
        if bytes(engine.mem_read(pc,16))==target[1]:
            engine.reg_write(UC_ARM_REG_PC,pc+16)
    def clock(engine,pc,size,data):
        blocks.append((pc,size))
    bind(cpu,receive,compact)
    cpu.hook_add(UC_HOOK_BLOCK,clock)
    cpu.emu_start(start,end)
    return calls,blocks,cpu.reg_read(UC_ARM_REG_R0),cpu.reg_read(UC_ARM_REG_PC)


class Range(TestCase):
    def test_unrelated_code_at_same_addresses(self):
        result=run(True,False)
        self.assertEqual(result,run(False,False))
        self.assertEqual(result[0],[(pc,4,(num,s)) for pc,num,s in ROWS])
        self.assertEqual(result[2],214)

    def test_exact_imports_and_clock(self):
        result=run(True,True)
        self.assertEqual(result,run(False,True))
        self.assertEqual(len(result[0]),53)
        self.assertEqual(result[2],2)

    def test_one_hook_and_no_interior_match(self):
        cpu=Mock()
        callback=Mock()
        install(cpu,callback,ROWS)
        cpu.hook_add.assert_called_once()
        handler=cpu.hook_add.call_args.args[1]
        for pc,num,s in ROWS:
            for offset in range(1,16):
                handler(cpu,pc+offset,2,None)
        callback.assert_not_called()
        for pc,num,s in ROWS:
            handler(cpu,pc,4,None)
            callback.assert_called_once_with(cpu,pc,4,(num,s))
            callback.reset_mock()

    def test_reject_bad_table_before_registration(self):
        cpu=Mock()
        for invalid in (ROWS[:-1],ROWS[::-1],ROWS[:1]+ROWS[:-1],
                        [(FIRST,1,b'b'*16)]+ROWS[1:],[(FIRST,2,THUNK)]+ROWS[1:],
                        [(FIRST,None,ROWS[0][2])]+ROWS[1:]):
            self.assertRaises(ValueError,install,cpu,None,invalid)
        cpu.hook_add.assert_not_called()
