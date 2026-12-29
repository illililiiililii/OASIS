"""Exercise first-block hook semantics without any guest firmware or phone."""
from struct import pack
import unittest
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_BLOCK, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_PC

BASE=0x10000


def engine():
    u=Uc(UC_ARCH_ARM,UC_MODE_ARM)
    u.mem_map(BASE,4096)
    u.mem_write(BASE,pack('<3I',0xe2811001,0xe2500001,0x1afffffc))
    u.reg_write(UC_ARM_REG_R0,6)
    return u


class Blocks(unittest.TestCase):
    def test_single(self):
        u=engine()
        trace=[]
        def callback(uc,address,size,tag):
            trace.append((address,size,uc.reg_read(UC_ARM_REG_PC),uc.reg_read(UC_ARM_REG_R1),tag))
        u.hook_add(UC_HOOK_BLOCK,callback,'first')
        u.emu_start(BASE,BASE+12)
        self.assertEqual(trace,[(BASE,12,BASE,i,'first') for i in range(6)])
        self.assertEqual(u.reg_read(UC_ARM_REG_R0),0)

    def test_stop_blocks_subscribers(self):
        u=engine()
        events=[]
        def first(cpu,address,size,tag):
            events.append('a')
            if cpu.reg_read(UC_ARM_REG_R1)==2:
                cpu.emu_stop()
        u.hook_add(UC_HOOK_BLOCK,first)
        u.hook_add(UC_HOOK_BLOCK,lambda *args:events.append('b'))
        u.emu_start(BASE,BASE+12)
        self.assertEqual(''.join(events),'ababa')
        self.assertEqual(u.reg_read(UC_ARM_REG_R1),2)

    def test_append_during_callback(self):
        u=engine()
        events=[]
        def first(cpu,address,size,tag):
            events.append('a')
            if len(events)==1:
                cpu.hook_add(UC_HOOK_BLOCK,lambda *args:events.append('b'))
        u.hook_add(UC_HOOK_BLOCK,first)
        u.emu_start(BASE,BASE+12)
        # 2.1.4 inlines a sole block hook. A subscriber added in this
        # translation is visible on the next emulation after a cache flush.
        self.assertEqual(''.join(events),'a'*6)
        self.assertEqual(len(u._callbacks),2)
        u.ctl_flush_tb()
        u.reg_write(UC_ARM_REG_R0,3)
        u.emu_start(BASE,BASE+12)
        self.assertEqual(''.join(events),'a'*6+'ab'*3)

    def test_append_to_existing_list(self):
        u=engine()
        events=[]
        def first(cpu,address,size,tag):
            events.append('a')
            if len(events)==1:
                cpu.hook_add(UC_HOOK_BLOCK,lambda *args:events.append('c'))
        u.hook_add(UC_HOOK_BLOCK,first)
        u.hook_add(UC_HOOK_BLOCK,lambda *args:events.append('b'))
        u.emu_start(BASE,BASE+12)
        self.assertEqual(''.join(events),'abc'*6)

    def test_delete_self_during_callback(self):
        u=engine()
        events=[]
        def first(cpu,address,size,tag):
            events.append('a')
            cpu.hook_del(key)
        key=u.hook_add(UC_HOOK_BLOCK,first)
        u.hook_add(UC_HOOK_BLOCK,lambda *args:events.append('b'))
        u.emu_start(BASE,BASE+12)
        self.assertEqual(''.join(events),'a'+'b'*6)
        self.assertEqual(u.reg_read(UC_ARM_REG_R1),6)

    def test_filtered_and_instruction_hooks(self):
        u=engine()
        events=[]
        def subscriber(cpu,address,size,tag):
            events.append(tag)
        u.hook_add(UC_HOOK_BLOCK,subscriber,'x',BASE+4,BASE+8)
        u.hook_add(UC_HOOK_BLOCK,subscriber,'a',BASE,BASE)
        u.hook_add(UC_HOOK_CODE,subscriber,'c',BASE+4,BASE+4)
        u.emu_start(BASE,BASE+12)
        self.assertEqual(''.join(events),'ac'*6)

    def test_instruction_budget_and_resume(self):
        u=engine()
        events=[]
        u.hook_add(UC_HOOK_BLOCK,lambda uc,a,s,t:events.append((a,s)))
        u.emu_start(BASE,BASE+12,count=4)
        self.assertEqual(events,[(BASE,12)]*2)
        self.assertEqual(u.reg_read(UC_ARM_REG_R1),2)
        self.assertEqual(u.reg_read(UC_ARM_REG_PC),BASE+4)
        u.emu_start(BASE+4,BASE+12)
        self.assertEqual(events[2:],[(BASE+4,8)]+[(BASE,12)]*4)
        self.assertEqual(u.reg_read(UC_ARM_REG_R1),6)
