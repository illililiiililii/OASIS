"""Exercise PC instrumentation independently of the phone or the CE image."""
import unittest
from types import SimpleNamespace

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_SP
from oasis42_observe import Bulk, Resources


class Bench(unittest.TestCase):
    def test_bulk(self):
        port = SimpleNamespace(backend=SimpleNamespace(invoke=lambda fn: fn()))
        stats = Bulk(port).stats
        results = iter([b'abc', b'', b'd'])

        def read():
            return next(results)

        self.assertEqual([port.backend.invoke(read) for _ in range(3)], [b'abc', b'', b'd'])
        with self.assertRaises(StopIteration):
            port.backend.invoke(read)
        self.assertEqual((stats['read_calls'], stats['read_bytes'], stats['read_failed']), (3, 4, 1))

    def test_resources(self):
        base = 0x10000
        cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cpu.mem_map(base, 0x40000)
        code = bytearray(0x32000)
        for i, thunk in enumerate([0x10a0, 0x10b0, 0x1000, 0x1030]):
            site = 0x1500 + 8*i
            bl = 0xeb000000 | (((thunk-site-8)//4) & 0xffffff)
            code[site:site+8] = bl.to_bytes(4,'little') + bytes.fromhex('0000a0e1')
            code[thunk:thunk+4] = bytes.fromhex('1eff2fe1')
        code[0x10b0:0x10b8] = bytes.fromhex('0000a0e31eff2fe1')
        cpu.mem_write(base, bytes(code))
        obs = Resources(cpu, base, code)
        cpu.reg_write(UC_ARM_REG_SP, 0x46000)
        cpu.reg_write(UC_ARM_REG_R0, 1234)
        cpu.reg_write(UC_ARM_REG_R1, 4096)
        cpu.emu_start(base+0x1500, base+0x1508)
        self.assertEqual(obs.live, 4096)
        cpu.emu_start(base+0x1508, base+0x1510)
        self.assertEqual((obs.live, obs.peak), (0,4096))
        cpu.reg_write(UC_ARM_REG_R0, 42)
        cpu.emu_start(base+0x1510, base+0x1518)
        self.assertEqual(obs.sample()['handles'], {'event':1})
        cpu.emu_start(base+0x1518, base+0x1520)
        self.assertEqual((obs.handles, obs.pending), ({}, {}))
