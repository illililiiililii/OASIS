"""Observer must report, never correct, the clock seen by the test DLL."""
import struct
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock,patch
from unicorn.arm_const import UC_ARM_REG_LR,UC_ARM_REG_R0,UC_ARM_REG_PC
from check89_guest import Filetime89
from gd13my_guest_clock import install_test_filetime


class Clock89(TestCase):
    def test_observed_values_equal_unmodified_host_utc(self):
        rom=dict(address_alias_delta='0',contents=[dict(name='coredll.dll')])
        dll=dict(exports=[dict(name='GetSystemTimeAsFileTime',rva='0x100')],
                 sections=[dict(rva='0x100',flags='0x20000000',size=32,stored_bytes=32,
                                runtime_va='0x2000',stored_va='0x3000')])
        cpu=Mock()
        run=SimpleNamespace(image=b'',cpu=cpu,contains_ram=lambda a,n:0x4000<=a<0x4008 and n==4,
                            clock_ticks=Mock(side_effect=[1,10,32778,65546]))
        cpu.reg_read.side_effect={UC_ARM_REG_R0:0x4000,UC_ARM_REG_LR:9}.__getitem__
        probe=Filetime89()
        writes=[]
        cpu.mem_write.side_effect=lambda a,b:writes.append((a,b))
        start=1_790_000_000_950_000_000
        readings=(start,start,start+3_800_000_055,start-2_000_000_000)
        with patch('time.time_ns',side_effect=readings), \
             patch('phase1_rom.inspect_rom',return_value=(rom,None)), \
             patch('phase1_rom.module_details',return_value=dll), \
             patch('gd13my_arm.translate',side_effect=lambda c,a:SimpleNamespace(physical=0x3000 if a==0x2000 else a)):
            install_test_filetime(run,sample=probe.sample)
        hook=cpu.hook_add.call_args.args[1]
        # Ignore the unmatched return address. Exercise a large positive
        # wall delta and a backward clock step. Both must remain visible.
        for i,ns in enumerate(readings):
            if i==1:probe.anchor=9
            with patch('builtins.print'):
                hook(cpu,0x2000,4,0x3000)
            self.assertEqual([a for a,_ in writes],[0x4000,0x4004])
            self.assertEqual(struct.unpack('<Q',b''.join(b for _,b in writes))[0],ns//100+116444736000000000)
            cpu.reg_write.assert_called_with(UC_ARM_REG_PC,9)
            writes.clear()
        self.assertEqual(probe.points,[[0,0,0,0],[32768,3800000055,4000,3000*32768],
                                       [65536,-2000000000,-2000,-4000*32768]])


class ArmClock(TestCase):
    def test_passive_sample(self):
        from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
        from unicorn.arm_const import UC_ARM_REG_R5, UC_ARM_REG_CPSR
        import pefile
        from build_ff10 import WORK
        from check89_clockarm import observe,compare_site
        img=WORK/'astra88/sw3/stream23/isolated-field-diagnostic-batch/i30usb.dll'
        if not img.is_file():self.skipTest('private A010 SW88 PE required')
        with pefile.PE(data=img.read_bytes()) as pe:
            site=compare_site(pe)
            pc,signature=site
            code=pe.get_memory_mapped_image()
            base=pe.OPTIONAL_HEADER.ImageBase
        def execute(pair,observer):
            cpu=Uc(UC_ARCH_ARM,UC_MODE_ARM)
            cpu.mem_map(base,(len(code)+4095)&~4095)
            cpu.mem_write(base,code)
            cpu.reg_write(UC_ARM_REG_R0,pair[0])
            cpu.reg_write(UC_ARM_REG_R5,pair[1])
            seen=[]
            if observer:observe(cpu,base,site,cpu.mem_read,seen)
            # The rejection block is outside the comparison and expects a full stack.
            disp=struct.unpack_from('<I',code,pc+8)[0]&0xffffff
            if disp&0x800000:disp-=1<<24
            reject=base+pc+16+4*disp
            end=base+pc+24 if abs(pair[0]-pair[1])<=2000 else reject
            cpu.emu_start(base+pc,end,count=6)
            self.assertEqual(cpu.reg_read(UC_ARM_REG_PC),end)
            assert seen==([list(pair)] if observer else [])
            self.assertEqual(cpu.mem_read(base+pc-16,len(signature)),signature)
            return tuple(cpu.reg_read(r) for r in (UC_ARM_REG_PC,UC_ARM_REG_R0,UC_ARM_REG_R5,UC_ARM_REG_CPSR))
        for pair in [(2400,4000),(2000,4000),(4000,2000),(1999,4000),(4001,2000)]:
            with self.subTest(pair=pair):
                result=execute(pair,True)
                self.assertEqual(result,execute(pair,False))
                self.assertEqual(result[0]==base+pc+24,abs(pair[0]-pair[1])<=2000)
        fake=Mock()
        rows=[]
        observe(fake,base,site,lambda a,n:bytes(n),rows)
        fake.hook_add.call_args.args[1](fake,base+pc,4,None)
        self.assertFalse(rows)
        fake.reg_read.assert_not_called()
