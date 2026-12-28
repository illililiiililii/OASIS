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
