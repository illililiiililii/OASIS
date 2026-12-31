"""Two independently mapped ARM applications. Intercept before Parrot I/O."""
import unittest
from pathlib import Path
from struct import pack, unpack
import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR,
                              UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
import test_gd13my_home_arm as home
from media17_lab import build

M, STATUS, ROUTE, AUX, SHARED, SP = (0x200000,0x204000,0x205000,0x206000,0x207000,0x20f000)
STOP = 0x20ff00


@unittest.skipUnless(home.COMPILER and home.EXPORTS and (home.BASE/'APP.hdr').exists(), 'Requires .061 bench')
class BluetoothArm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        apps = build(bluetooth=True)
        exports = home.rom_exports(Path(home.EXPORTS))
        cls.names = {v:k for k,v in exports.items()}
        cls.nav = pefile.PE(data=apps[home.NAVI_EXE])
        cls.bt = pefile.PE(data=apps['/Application/BT/btHAbigP.exe'])
        cls.av = pefile.PE(data=apps[home.AV_EXE])

    def setUp(self):
        a = self.a = home.AvBridgeArmTests('runTest')
        a.pe = self.av
        a.imports = {self.names[i.ordinal]:i.address for i in self.av.DIRECTORY_ENTRY_IMPORT[-1].imports}
        a.setUp()
        for name in ('lSoundGetBasicStatusReceived','lSoundGetMuteValue','lSoundSendMuteToggleCode'):
            a.fake[name] = 0
        a.source = 0xc9
        c = self.c = Uc(UC_ARCH_ARM,UC_MODE_ARM)
        c.mem_map(0x10000,self.bt.OPTIONAL_HEADER.SizeOfImage)
        c.mem_write(0x10000,self.bt.get_memory_mapped_image())
        c.mem_map(M,0x10000)
        self.apis = {}
        for idx,i in enumerate(self.bt.DIRECTORY_ENTRY_IMPORT[-1].imports):
            pc = M+0xf800+4*idx
            self.apis[pc] = self.names[i.ordinal]
            c.mem_write(i.address,pack('<I',pc))
        for p,x in ((0xab900,M),(0xab90c,M),(M+0x2bbc,STATUS),(M+0x2bc4,ROUTE),
                    (M+0x2bd0,AUX),(M+0x2bac,AUX+0x400),(AUX+0x400,0x1234)):
            c.mem_write(p,pack('<I',x))
        for p in (M+0xc18,M+0xc1b,STATUS+0x3ec,STATUS+0x404,M+0x2a49):
            c.mem_write(p,b'\1')
        self.keys = []
        self.buttons = []
        self.front = home.PANEL
        self.camera = False
        self.invalidate_track_at_foreground = False
        self.replace_at_foreground = None
        c.hook_add(UC_HOOK_CODE,self.step)
        self.poll()

    def step(self,c,pc,size,user):
        if pc in (STOP,0x111bc):
            c.emu_stop()
            return
        name = self.apis.get(pc)
        if not name and pc not in (0x539d0,0x59efc,0x59f0c,0x5a210,0x5a2fc,0x634b0,0x5d0c8,
                                   0x5edbc,0x7d7e8,0x5a400,0x5a3e0,0x74ee4):
            return
        x,y,z,w = [c.reg_read(r) for r in (UC_ARM_REG_R0,UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3)]
        sp = c.reg_read(UC_ARM_REG_SP)
        val = 0
        if name in ('InterlockedExchange','InterlockedCompareExchange'):
            val = home.word(c,x)
            if name=='InterlockedExchange' or val==z:
                c.mem_write(x,pack('<I',y))
        elif name=='MultiByteToWideChar':
            dst,cap = unpack('<II',c.mem_read(sp,8))
            data = c.mem_read(z,w).decode().encode('utf-16le')
            self.assertLessEqual(len(data),2*cap)
            c.mem_write(dst,data)
            val = len(data)//2
        elif name in ('FindWindowW','CreateEventW'):
            label = c.mem_read(x if name=='FindWindowW' else w,100).decode('utf-16le','ignore').split('\0')[0]
            if name=='FindWindowW':
                val = home.PANEL if label=='I30.GD13MY.Home.1' else 0
            else:
                val = 51 if 'StockCamera' in label else 50
        elif name=='WaitForSingleObject':
            val = 258 if x==51 and not self.camera else 0
        elif name=='GetForegroundWindow':
            if self.replace_at_foreground:
                off,value=self.replace_at_foreground
                self.replace_at_foreground=None
                c.mem_write(SHARED+off,pack('<I',value))
            if self.invalidate_track_at_foreground:
                c.mem_write(M+0x2a49, b'\0')
                self.invalidate_track_at_foreground = False
            val = self.front
        elif name:
            val = dict(CreateFileMappingW=1,MapViewOfFile=SHARED,CloseHandle=1,
                       GetTickCount=self.a.tick,GetLastError=183)[name]
        elif pc==0x539d0:
            self.buttons.append((y,w,home.word(c,sp)))
        elif pc==0x5a210:
            c.mem_write(x,bytes([y])*z)
        elif pc==0x634b0:
            c.mem_write(z+0x41,b'\1')
        elif pc==0x5a400:
            val = c.mem_read(x,256).index(0)
        elif pc==0x5a3e0:
            c.mem_write(x,bytes(c.mem_read(y,z)))
        elif pc==0x7d7e8:
            self.assertEqual((x,y,z,w),(0x1234,0,0x34,2))
            self.keys.append(unpack('<II',c.mem_read(sp,8)))
        c.reg_write(UC_ARM_REG_R0,val)
        c.reg_write(UC_ARM_REG_PC,c.reg_read(UC_ARM_REG_LR))

    def run_arm(self,start,end):
        c = self.c
        c.reg_write(UC_ARM_REG_SP,SP)
        c.reg_write(UC_ARM_REG_LR,STOP)
        c.emu_start(start,0,count=20000)
        self.assertEqual(c.reg_read(UC_ARM_REG_PC),end)
        self.assertEqual(c.reg_read(UC_ARM_REG_SP),SP)

    def metadata(self,attr,s):
        self.c.mem_write(M+0x8000,s.encode()+b'\0')
        self.c.reg_write(UC_ARM_REG_R2,attr)
        self.c.reg_write(UC_ARM_REG_R3,M+0x8000)
        self.run_arm(0x65b50,STOP)

    def poll(self):
        a,c = self.a,self.c
        c.mem_write(SHARED,bytes(a.cpu.mem_read(home.STACK,328)))
        self.run_arm(0x111b8,0x111bc)
        self.assertEqual(c.reg_read(UC_ARM_REG_R0),SP)
        a.cpu.mem_write(home.STACK,bytes(c.mem_read(SHARED,328)))
        a.sample(0,[0]*6)

    def command(self,cmd):
        a = self.a
        flags = home.word(a.cpu,home.STACK+4)
        self.assertEqual(flags & 0x711,0x511)
        a.cpu.mem_write(home.STACK+192,pack("<I",self.front))
        a.command(home.PANEL,a.tick,cmd,flags & 0xffc00760)
        a.wake_listener(home.PANEL)
        self.assertEqual(home.word(a.cpu,home.STACK+164),cmd)

    def test_home_touch_through_av_and_stock_bluetooth(self):
        nav = home.HomeArmTests('runTest')
        nav.pe = self.nav
        nav.setUp()
        nav.av_update(0,0)
        self.front = home.MAP
        base = home.STACK+0x400
        for x,key in ((600,6),(600,5),(470,4),(740,8)):
            self.keys.clear()
            self.a.tick += 200
            nav.tick = self.a.tick
            nav.cpu.mem_write(base,bytes(self.a.cpu.mem_read(home.STACK,328)))
            nav.cpu.mem_write(nav.state+48,pack('<I',base))
            nav.av_update(0,home.word(nav.cpu,base+4))
            for msg in (0x201,0x202):
                nav.msg(msg,x,316,window=home.PANEL)
            self.assertEqual(home.word(nav.cpu,base+192),home.MAP)
            self.a.cpu.mem_write(home.STACK,bytes(nav.cpu.mem_read(base,328)))
            self.a.wake_listener(home.PANEL)
            self.poll()
            self.assertEqual(home.word(self.a.cpu,home.STACK+4),0x502)
            self.poll()
            self.assertEqual(self.keys,[(key,1),(key,0)])

    def test_original_button_geometry_and_native_commands(self):
        dialog = M+0x9000
        self.c.mem_write(dialog+0x834,pack('<I',M))
        self.c.mem_write(ROUTE+0x10,pack('<I',M))
        self.c.reg_write(UC_ARM_REG_R0,dialog)
        self.run_arm(0x31644,STOP)
        self.assertEqual(sorted(self.buttons[:3],key=lambda t:t[1]),
                         [(1,25,409),(3,216,409),(2,407,409)])
        for button,key in ((3,6),(3,5),(1,4),(2,8)):
            self.keys.clear()
            self.c.reg_write(UC_ARM_REG_R0,dialog)
            self.c.reg_write(UC_ARM_REG_R1,button)
            self.run_arm(0x31b78,STOP)
            self.assertEqual(self.keys,[(key,1),(key,0)])

    def test_transport(self):
        for cmd,key in ((4,6),(4,5),(1,4),(2,8)):
            self.keys.clear()
            self.command(cmd)
            self.poll()
            self.poll()
            self.assertEqual(self.keys,[(key,1),(key,0)])

    def test_metadata(self):
        def caption():
            return self.a.cpu.mem_read(home.STACK+28,128).decode('utf-16le').split('\0')[0]
        self.metadata(1,'한 곡')
        self.metadata(2,'가수')
        self.poll()
        self.assertEqual(caption(),'한 곡\x1f가수')
        self.metadata(1,'새 곡')
        self.poll()
        self.assertEqual(caption(),'새 곡')
        self.c.mem_write(M+0xc18,b'\0')
        self.poll()
        self.assertEqual(caption(),'')
        self.assertEqual(home.word(self.a.cpu,home.STACK+4),0x502)

    def test_unknown_playback_or_profile_disables_controls(self):
        for off,value in ((STATUS+0x404,255),(M+0xc1b,0),(STATUS+0x3f1,1),(ROUTE+0x237,1)):
            original = bytes(self.c.mem_read(off,1))
            self.c.mem_write(off,bytes([value]))
            self.poll()
            self.assertEqual(home.word(self.a.cpu,home.STACK+4),0x502)
            self.c.mem_write(off,original)
            self.poll()

    def test_track_invalidation_cancels_queued_toggle_without_blocking_fresh_input(self):
        self.metadata(1, '기존 곡')
        self.poll()
        self.command(4)

        self.c.mem_write(M+0x2a49, b'\0')
        self.poll()
        self.assertFalse(self.keys)
        self.assertEqual(home.word(self.a.cpu, home.STACK+28) & 0xffff, 0)

        self.c.mem_write(M+0x2a49, b'\1')
        self.metadata(1, '새 곡')
        self.poll()
        self.command(4)
        self.poll()
        self.assertEqual(self.keys, [(6, 1), (6, 0)])

    def test_track_is_rechecked_after_publishing_the_bluetooth_snapshot(self):
        self.metadata(1, '기존 곡')
        self.poll()
        self.command(4)
        self.invalidate_track_at_foreground = True

        self.poll()
        self.assertFalse(self.invalidate_track_at_foreground)
        self.assertFalse(self.keys)

    def test_home_intent_survives_only_while_source_and_owner_are_current(self):
        # AV and Home can update the shared view while BT waits in GWES.
        # Keep the local peer and transport state intact throughout.
        for cmd in (4,1,2):
            for field,value in ((4,0x224),(8,0)):
                with self.subTest(command=cmd,offset=field):
                    self.setUp()
                    self.command(cmd)
                    self.replace_at_foreground=field,value
                    self.poll()
                    self.assertIsNone(self.replace_at_foreground)
                    self.assertEqual(self.keys,[])
                    self.assertEqual(home.word(self.a.cpu,home.STACK+164),0)
                    self.a.cpu.mem_write(home.STACK+8,pack('<I',home.PANEL))
                    self.poll()
                    self.assertEqual(self.keys,[])
                    self.command(4)
                    self.poll()
                    self.assertEqual(self.keys,[(6,1),(6,0)])

    def test_expired_snapshot_and_metadata_boundaries(self):
        self.metadata(1,'a'*62+'🚗')
        self.poll()
        self.assertEqual(self.a.cpu.mem_read(home.STACK+28,126).decode('utf-16le'),'a'*62+'\0')
        self.a.tick += 1001
        self.a.sample(0,[0]*6)
        self.assertEqual(home.word(self.a.cpu,home.STACK+4),0x502)
        self.assertEqual(home.word(self.a.cpu,home.STACK+28) & 65535,0)

    def test_invalidation(self):
        for cause in ('camera','route','focus','peer','timeout','pause','track','detach','drive','source'):
            with self.subTest(cause=cause):
                self.setUp()
                self.command(4)
                if cause=='camera': self.camera = True
                if cause=='route': self.c.mem_write(STATUS+0x3ee,b'\1')
                if cause=='focus': self.front = 0
                if cause=='peer': self.c.mem_write(M+0xbb4,b'\2')
                if cause=='timeout': self.a.tick += 751
                if cause=='pause': self.c.mem_write(STATUS+0x404,b'\2')
                if cause=='track': self.metadata(1,'다음')
                if cause=='detach': self.c.mem_write(M+0xc1b,b'\0')
                if cause=='drive': self.a.drive = 1
                if cause=='source': self.a.source = 0xad
                self.a.sample(0,[0]*6)
                self.poll()
                self.assertFalse(self.keys)
