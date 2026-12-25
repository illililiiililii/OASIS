"""Exercise .061 My Menu rendering and item 10 dispatch in isolated Unicorn RAM.

No guest IPC, destination data, volume commands or writes to a real image.
"""
import unittest
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_R5, UC_ARM_REG_R11, UC_ARM_REG_SP,
                               UC_ARM_REG_PC, UC_ARM_REG_LR)
from oasis53_arm import Arm, TMP, REG, stock

MENU, UI, MAP, FLAGS, APP = (TMP+i*0x1000 for i in range(5))
SLOT, SUB, OBJ, TABLE, ROUTE = (TMP+i*0x1000 for i in (5,6,7,8,16))
MIRROR = TMP+0x6000
# +2fbf1 must remain separate from stack, flags and active route.
BACK = MIRROR+0x2fbf1
SP = TMP+0x3e000
PAUSE = 0x4000


class Guidance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = {'GDdNavi.exe':stock()['GDdNavi.exe']}

    def setUp(self):
        a=self.a=Arm(self.files,'GDdNavi.exe')
        self.log=[]
        for ptr,value in (
                (0x4dd890, FLAGS), (0x4dd88c,APP), (0x50490c,0),
                (MENU+0x28,TABLE), (MENU+0x2c,37), (MENU+0x48,10),
                (MENU+0x78,99), (MENU+0x7c,UI), (UI+0x10,MAP),
                (MAP+0x33c,SUB), (SUB+8,ROUTE), (ROUTE+0x8628,1),
                (MAP+0x330,OBJ), (OBJ+4,0xde0001), (MAP+0x37c,SLOT),
                (MAP+0x344,SUB), (FLAGS+0x389c,TMP+0x19000),
                (TMP+0x19320,MIRROR), (FLAGS+0x686,0x9c080032),
                (APP+0x1c,TMP+0x1000)):
            a.put(ptr,value)
        # The map's transport, renderers, persistence and dialog are observers.
        # Keep the selection predicates, dispatch and both real stores intact.
        for pc in (0x1918c,0x1d8d4,0x1f4dc,0x26f64,0x11c2c8,0x11dbfc,
                   0x2fad0,0x102538,0xb954c,0x18ee4):
            a.u.hook_add(UC_HOOK_CODE,self.observe,begin=pc,end=pc)

    def observe(self,u,pc,size,ctx):
        args=[u.reg_read(r) for r in REG]
        if pc==0x1d8d4:
            addr=self.a.get(u.reg_read(UC_ARM_REG_SP))
            args.append(bytes(u.mem_read(addr,20)).decode('utf-16le').split(chr(0))[0])
        self.log.append((pc,args))
        u.reg_write(REG[0],0)
        u.reg_write(UC_ARM_REG_PC,u.reg_read(UC_ARM_REG_LR))

    def calls(self,pc):
        return [args for call,args in self.log if call==pc]

    def render(self):
        self.log.clear()
        u=self.a.u
        u.reg_write(UC_ARM_REG_SP,SP)
        u.reg_write(UC_ARM_REG_R11,SP+0x900)
        u.reg_write(UC_ARM_REG_R5,MENU)
        u.emu_start(0x10271c,0x102c3c,count=800)
        self.assertEqual(u.reg_read(UC_ARM_REG_PC),0x102c3c)
        self.assertEqual(self.a.get(MENU+0x60),10)
        return self.calls(0x1918c),self.calls(0x1d8d4)

    def test_availability_is_not_the_caption(self):
        for active,mode,busy,expected in ((0,1,0,1),(1,1,0,2),(1,1,1,1),
                                          (1,9,0,2),(1,0,0,1)):
            self.a.put(ROUTE+0x8628,active)
            self.a.put(OBJ+4,0xde0000+mode)
            self.a.put(MAP+0x39c,SLOT)
            self.a.put(SLOT+0x3c,busy)
            states,labels=self.render()
            self.assertEqual(states,[[UI,37,expected,99]])
            self.assertEqual(labels,[[UI,99,37,1,'안내중지']])
        self.assertEqual(self.a.get(FLAGS+0x686),0x9c080032)

    def test_forced_dispatch_ignores_unavailable_state(self):
        # This is a direct call of the isolated dispatch tail, not a touch.
        self.a.put(ROUTE+0x8628,0)
        self.assertEqual(self.render()[0],[[UI,37,1,99]])
        self.assertEqual(self.a.run(0x101718,MENU,0),0)
        self.assertEqual(self.a.get(BACK),1)
        self.assertEqual(self.a.get(FLAGS+0x686),0x9c080032|PAUSE)

    def test_dispatch_is_a_toggle(self):
        for value,caption in ((1,'안내재개'),(0,'안내중지')):
            self.render()
            self.log.clear()
            self.assertEqual(self.a.run(0x101718,MENU,0),0)
            self.assertEqual(self.a.get(FLAGS+0x686),0x9c080032 | value*PAUSE)
            self.assertEqual(self.a.get(BACK),value)
            self.assertEqual([r[:3] for r in self.calls(0x11c2c8)],
                             [[SUB,0,1-value],[SUB,1,1-value]])
            self.assertEqual(self.calls(0x11dbfc)[0][:3],[MAP,1-value,1-value])
            self.assertEqual(self.calls(0x1d8d4),[[UI,99,37,1,caption]])
            self.assertEqual(self.calls(0x2fad0)[0][0],FLAGS)
            self.assertEqual(self.render(),([[UI,37,2,99]],[[UI,99,37,1,caption]]))


if __name__=='__main__':
    unittest.main()
