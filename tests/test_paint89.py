import unittest
from struct import pack,unpack
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0 as R, UC_ARM_REG_PC as PC, UC_ARM_REG_SP as SP, UC_ARM_REG_LR as LR
from check89_paint import ENTRY,SITE,API,build

OWNER=0x301000
RENDER=OWNER+0x60
GROUP=RENDER+0xe4
BITMAP=0x302000
X=0x302400
STACK=0x304000
HANDLE=0xc8760285
FIELDS={OWNER+44:RENDER,OWNER+48:0,
        RENDER+24:1,RENDER+0x2c:800,RENDER+0x30:480,RENDER+0x34:1,
        RENDER+0x44:1,RENDER+0x48:0,RENDER+0x4c:0,RENDER+0x64:0,RENDER+0x68:GROUP,
        RENDER+0x6c:1,GROUP+4:3,GROUP+8:0,GROUP+0x20:BITMAP,GROUP+0x38:X,
        GROUP+0x28:0xc600ff,GROUP+0x30:0,GROUP+0x3c:0,GROUP+0x5c:0,BITMAP+5:HANDLE,X:0}
FIELDS.update({RENDER+i:0 for i in (0x74,0x7c,0x84,0x8c,0x94,0x9c,0xa4,0xac,0xbc,0xc4)})
for start in (RENDER+0x1c,GROUP+16):
    FIELDS.update({start+4*i:v for i,v in enumerate((0,0,800,480))})


class Direct(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.code,cls.symbols=build()

    def invoke(self,*,values=None,regs=None,fail=None):
        c=Uc(UC_ARCH_ARM,UC_MODE_ARM)
        c.mem_map(0x50000,0x70000)
        c.mem_write(ENTRY,self.code)
        c.mem_map(0x300000,0x5000)
        for p,v in (FIELDS|dict(values or {})).items():c.mem_write(p,pack('<I',v))
        original=bytes(c.mem_read(OWNER,0x1800))
        args={**{R+i:0x7010+i for i in range(13)},R:RENDER,R+1:123,R+4:OWNER,
              SP:STACK,LR:SITE+4}|dict(regs or {})
        for reg,val in args.items():c.reg_write(reg,val)
        events=[]
        def stub(cpu,pc,size,data):
            def result(value):
                cpu.reg_write(R,value)
                cpu.reg_write(PC,cpu.reg_read(LR))
            x,y=cpu.reg_read(R),cpu.reg_read(R+1)
            if pc in (API['render89'],args[LR]):
                cpu.emu_stop()
                return
            if pc not in API.values():return
            self.assertEqual(cpu.reg_read(SP)%8,0)
            if pc==API['compatible89']:
                events.append('new')
                self.assertEqual(x,123)
                result(0 if fail=='new' else 0x9876)
            elif pc==API['select89']:
                self.assertEqual(x,0x9876)
                if y==HANDLE:
                    events.append('select')
                    result({'zero':0,'invalid':0xffffffff}.get(fail,0x401))
                else:
                    events.append('restore')
                    self.assertEqual(y,0x401)
                    result(HANDLE)
            elif pc==API['blt89']:
                events.append('blt')
                self.assertEqual([cpu.reg_read(R+i) for i in range(4)],[123,0,0,800])
                self.assertEqual(unpack('<5I',cpu.mem_read(cpu.reg_read(SP),20)),(480,0x9876,0,0,0xcc0020))
                result(0 if fail=='blt' else 1)
            elif pc==API['delete89']:
                events.append('release')
                self.assertEqual(x,0x9876)
                result(1)
        c.hook_add(UC_HOOK_CODE,stub)
        c.emu_start(ENTRY,0,count=300)
        for reg in (*range(R,R+12),SP):
            self.assertEqual(c.reg_read(reg),args[reg])
        self.assertEqual(bytes(c.mem_read(OWNER,0x1800)),original)
        return c.reg_read(PC),events

    def test_one_copy_and_release(self):
        self.assertEqual(self.invoke(),(SITE+4,['new','select','blt','restore','release']))

    def test_guard_changes_never_call_gdi(self):
        for addr,old in FIELDS.items():
            with self.subTest(addr=hex(addr)):
                alt=0 if old else 1
                self.assertEqual(self.invoke(values={addr:alt}),(API['render89'],[]))
        for reg,val in ((R,0),(R+1,0),(R+4,0),(LR,SITE+8),(R,RENDER+4)):
            self.assertEqual(self.invoke(regs={reg:val}),(API['render89'],[]))

    def test_api_error_releases_own_dc_before_fallback(self):
        for fail,events in [('new',['new']),('zero',['new','select','release']),
                            ('invalid',['new','select','release']),
                            ('blt',['new','select','blt','restore','release'])]:
            self.assertEqual(self.invoke(fail=fail),(API['render89'],events))
