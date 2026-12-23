"""Interrupted touches on the actual return65 NAVI ARM veneer, using fake CE windows."""
import unittest
from pathlib import Path
from struct import pack

import pefile
import test_gd13my_home_arm as home
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1

ENTRY=0x706


class RouteFixture(unittest.TestCase):
    setUp=home.HomeArmTests.setUp
    msg=home.HomeArmTests.msg
    home_api=home.NATIVE55_API+('SendMessageW','GetWindow','IsWindowVisible','GetSystemTime')
    def at_code(self,cpu,pc,size,arg):
        name=self.api_names.get(pc)
        hwnd=cpu.reg_read(UC_ARM_REG_R0)
        if name=='GetParent' and hwnd==ENTRY:
            result=home.RENDER
        elif name=='ClientToScreen' and hwnd==ENTRY:
            cpu.mem_write(cpu.reg_read(UC_ARM_REG_R1),pack('<ii',904,7))
            result=1
        elif name=='DefWindowProcW':
            result=0
        elif name=='WindowFromPoint':
            result=self.hit
        elif name=='IsWindowVisible':
            result=int(self.visible)
        else:
            return home.HomeArmTests.at_code(self,cpu,pc,size,arg)
        cpu.reg_write(UC_ARM_REG_R0,result)
        cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))


@unittest.skipUnless(home.COMPILER and home.EXPORTS and (home.BASE/'APP.hdr').exists(),
                     'Requires local NAVI test inputs')
class MapRoute65(unittest.TestCase):
    trial = 2
    pin = 'b5341ec998c90e5cb43a57af5a57f35e4f3573bbbb242547f1482c57a4e6c22b'
    extra = ()
    @classmethod
    def setUpClass(cls):
        stock = dict(home.app_files(*[(home.BASE/n).read_bytes() for n in home.ARCHIVE_NAMES]))[home.NAVI_EXE]
        raw=home.patch_navigation(stock,Path(home.COMPILER),home.rom_exports(Path(home.EXPORTS)),
            native_clock=True,home54=True,home55=True,native55=True,home56=True,home58=True,
            home59=True,home60=True,home61=True,home62=True,home63=True,map64=True,map65=cls.trial)
        from media17_lab import center_map_clock
        from hashlib import sha256
        raw=center_map_clock(raw)
        if sha256(raw).hexdigest()!=cls.pin:
            raise ValueError('wrong navigation build')
        cls.image=pefile.PE(data=raw)

    def setUp(self):
        f=self.f=RouteFixture()
        f.home_api += self.extra
        f.pe=self.image
        f.setUp()
        f.visible=f.map_bounds=True
        f.hit=f.renderer_parent=home.MAP
        f.renderer=home.RENDER
        f.cpu.mem_write(f.state+72,pack('<II',ENTRY,home.MAP))
        f.cpu.mem_write(f.state+104,pack('<I',1))
        f.cpu.mem_write(f.state+186,b'\x01')

    def touch(self,msg,x=140,window=home.MAP):
        f=self.f
        f.msg(msg,x,33,preprocess=True,window=window)
        return (home.word(f.cpu,f.state+92), f.cpu.mem_read(f.state+187,1)[0])

    def test_cancel_on_camera(self):
        self.assertEqual(self.touch(0x201),(1,1))
        self.f.camera=True
        self.assertEqual(self.touch(0x202),(0,0))
        self.assertEqual(home.word(self.f.cpu,self.f.state),0)

    def test_invisible(self):
        self.assertEqual(self.touch(0x201),(1,1))
        self.f.visible=False
        self.assertEqual(self.touch(0x202),(0,0))
        self.assertEqual(home.word(self.f.cpu,self.f.state),0)

    def test_drag_out(self):
        self.assertEqual(self.touch(0x201),(1,1))
        self.assertEqual(self.touch(0x200,210),(0,2))
        self.assertEqual(self.touch(0x200),(0,2))
        self.assertEqual(self.touch(0x202),(0,0))
        self.assertEqual(home.word(self.f.cpu,self.f.state),0)

    def test_capture_changed(self):
        self.assertEqual(self.touch(0x201),(1,1))
        self.assertEqual(self.touch(0x215),(0,0))
        self.assertEqual(self.touch(0x202),(0,0))
        self.assertEqual(home.word(self.f.cpu,self.f.state),0)

    def test_other_owner(self):
        self.assertEqual(self.touch(0x201),(1,1))
        self.f.foreground=0x708
        self.assertEqual(self.touch(0x202,window=0x708),(0,0))
        self.assertEqual(home.word(self.f.cpu,self.f.state),0)
        self.assertEqual(self.f.last,0xab520)

    def test_cover(self):
        self.assertEqual(self.touch(0x201),(1,1))
        self.f.hit=0x708
        self.assertEqual(self.touch(0x202),(0,0))
        self.assertEqual(home.word(self.f.cpu,self.f.state),0)


class MapRoute66(MapRoute65):
    trial = 3
    pin = 'b83b54043a25e668bd4a570d8ed2f44b2ca34f2834550ec11430db05c444967d'
    extra = ('waveOutOpen','waveOutPrepareHeader','waveOutWrite','waveOutReset',
             'waveOutUnprepareHeader','waveOutClose','Sleep')

    def test_lower_hit_margins(self):
        f=self.f
        for x,y,hit in ((419,415,0),(420,366,2),(539,467,2),(540,400,3),
                        (659,400,3),(660,400,7),(778,461,7),(779,467,7),
                        (780,400,0),(776,468,0),(776,365,0)):
            home.HomeArmTests.active(f)
            f.msg(0x201,x,y,window=home.PANEL)
            self.assertEqual(home.word(f.cpu,f.state+28),hit,(x,y))
            f.msg(0x1f,x,y,window=home.PANEL)
            self.assertEqual(home.word(f.cpu,f.state+28),0)
