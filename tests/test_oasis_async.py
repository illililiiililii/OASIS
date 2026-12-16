"""PC-only mailbox ownership faults. No CE, DSP ROM, USB or hardware."""
from pathlib import Path
from struct import pack, pack_into
import sys
from threading import get_ident, Event
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tools'))
from oasis_async import Independent
from oasis_surface import START, PIXELS, ARENA, REQUEST, Surface, DONE

RING, BASE, DEST = 0x81750000, 0x83c00000, START+0x50000
TOKEN = DEST + PIXELS


class Arm:
    def __init__(self):
        self.thread = get_ident()
        self.writes = []
        self.mem = {RING: bytearray(65536), BASE: bytearray(4096),
                    START: bytearray(96), DEST: bytearray(PIXELS+32)}

    def block(self, addr, length):
        if self.thread != get_ident():
            raise ValueError('guest accessed by DSP worker')
        for base, data in self.mem.items():
            if base <= addr and addr+length <= base+len(data):
                return memoryview(data)[addr-base:addr-base+length]
        raise ValueError('outside ARM memory')

    def mem_read(self, addr, length):
        return bytearray(self.block(addr, length))

    def mem_write(self, addr, value):
        self.writes.append(addr)
        self.block(addr, len(value))[:] = value


def worker(args, shadow):
    args.worker = get_ident()
    shadow.mem_write(BASE+0x804, bytes(4))
    while True:
        value = yield 0x42
        if value != 0x803:
            continue
        p = args.surface
        off = DEST-ARENA
        shadow.pool[off:off+PIXELS] = b'x'*PIXELS
        p.dma(DEST, PIXELS if args.fault != 'partial' else PIXELS-1)
        if args.fault == 'worker-input':
            shadow.pool[START-ARENA] ^= 1
        if args.fault == 'worker-token':
            shadow.pool[TOKEN-ARENA] ^= 1
        if args.fault == 'spill':
            p.foot.bad = 1
        args.entered.set()
        if args.dma_probe:
            args.dma_probe(DEST, 32, 2)
        if args.fault == 'exception':
            raise ValueError('fault')
        p.seal()
        shadow.mem_write(RING, bytes([1])+shadow.ring[1:])


class Handoff(unittest.TestCase):
    def setUp(self):
        self.arm = Arm()
        self.p = Surface()
        self.opts = SimpleNamespace(pa=RING, surface=self.p, current_tag=0x802,
                                    entered=Event(), fault=None)
        self.dsp = Independent(self.opts, self.arm, worker, BASE, 4096)
        self.addCleanup(self.dsp.close)
        self.assertNotEqual(self.opts.worker, get_ident())
        self.assertEqual(self.dsp.send(0x802), 0x42)
        self.arm.writes.clear()
        self.opts.current_tag = 0x803
        payload = bytearray(64)
        pack_into('<5I', payload, 0, 0x803, DEST, 0, START, 32)
        pack_into('<I', payload, 44, 1600)
        self.arm.mem_write(TOKEN, pack('<8I', REQUEST, 1, START, 32, 0,0,0,0))
        self.p.submit(self.arm, payload)

    def test_preemption_and_order(self):
        notified = []
        def rear(*args):
            self.assertEqual(self.arm.thread, get_ident())
            self.assertFalse(self.dsp.job.done())
            self.assertEqual(self.arm.mem_read(DEST,4), bytes(4))
            notified.append(args)
        self.dsp.issue(0x803, 12, rear)
        self.assertTrue(self.opts.entered.wait(3))
        with self.assertRaises(RuntimeError):
            self.dsp.issue(0x803, 13)
        with self.assertRaises(RuntimeError):
            self.dsp.send(0x804)
        ready = self.dsp.poll()
        if ready is None:
            self.dsp.job.result(3)
            ready = self.dsp.poll()
        self.assertEqual(notified, [(DEST,32,2)])
        self.assertEqual(ready[:2], (0x42,12))
        self.assertEqual(self.arm.writes, [TOKEN,DEST,RING])
        self.assertEqual(self.arm.mem_read(DEST,4), b'xxxx')
        reply = bytearray(48)
        pack_into('<H',reply,0,0x4803)
        pack_into('<HH',reply,10,800,480)
        pack_into('<I',reply,24,32)
        pic = self.p.complete(self.arm,reply)
        self.assertFalse(pic['fenced'])
        self.p.acknowledge(self.arm)
        self.assertEqual(self.arm.mem_read(TOKEN+16,4),pack('<I',DONE))
        self.arm.mem_write(TOKEN,bytes(32))
        self.p.check_return(self.arm)
        self.assertEqual(self.p.retired,1)
        self.assertIsNone(self.dsp.poll())

    def test_shutdown_in_dma(self):
        self.dsp.issue(0x803, 12, lambda *_: self.fail('abandoned callback'))
        self.assertTrue(self.opts.entered.wait(3))
        self.dsp.close()
        self.assertEqual(self.arm.writes,[TOKEN])
        self.assertIsNone(self.opts.arena)

    def test_cancel_from_probe(self):
        def cancel(*args):
            raise ValueError('cancel handoff')
        self.dsp.issue(0x803, 12, cancel)
        self.assertTrue(self.opts.entered.wait(3))
        with self.assertRaisesRegex(ValueError, 'cancel handoff'):
            while not self.dsp.resume.is_set():
                self.dsp.poll()
        self.dsp.close()
        self.assertEqual(self.arm.writes,[TOKEN])

    def test_fault(self):
        self.opts.fault = 'exception'
        self.dsp.issue(0x803, 12)
        with self.assertRaises(ValueError):
            self.dsp.job.result(3)
        with self.assertRaises(ValueError):
            self.dsp.poll()
        self.assertEqual(self.arm.writes,[TOKEN])


def conflict(mode):
    def test(self):
        self.opts.fault = mode
        self.dsp.issue(0x803, 12)
        self.dsp.job.result(3)
        if mode == 'sequence':
            self.p.seq += 1
        if isinstance(mode,int):
            self.arm.block(mode,1)[0] ^= 1
        with self.assertRaises(ValueError):
            self.dsp.poll()
        self.assertEqual(self.arm.writes,[TOKEN])
        with self.assertRaises(RuntimeError):
            self.dsp.poll()
    return test


for mode in [RING, START, DEST, TOKEN, 'partial', 'worker-input', 'spill', 'worker-token', 'sequence']:
    setattr(Handoff,'test_conflict_'+str(mode),conflict(mode))

if __name__ == '__main__':
    unittest.main()
