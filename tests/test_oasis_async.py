"""PC-only mailbox ownership faults. No CE, DSP ROM, USB or hardware."""
from pathlib import Path
from struct import pack, pack_into
import sys
from threading import get_ident
from types import SimpleNamespace
from time import monotonic, sleep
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
                    START: bytearray(96), DEST: bytearray(PIXELS+64)}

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
        if args.dma_probe:
            args.dma_probe(DEST, 32, 2)
        if args.fault == 'exception':
            raise ValueError('fault')
        p.seal()
        ring = bytearray(shadow.ring)
        pack_into('<III',ring,0x4c,0x1068,0,2 if args.fault=='duplicate' else 1)
        pack_into('<III',ring,0x1068,0x4803,24,65500 if args.fault=='overrun' else 0x1100)
        pack_into('<H',ring,0x1100,0x4803)
        pack_into('<HH',ring,0x110a,800,480)
        pack_into('<I',ring,0x1118,32)
        if args.fault == 'status':
            ring[0x1104] = 1
        shadow.mem_write(RING,ring)


class Handoff(unittest.TestCase):
    def setUp(self):
        self.arm = Arm()
        self.p = Surface()
        self.opts = SimpleNamespace(pa=RING, surface=self.p, current_tag=0x802,
                                    fault=None)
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
        self.payload = payload
        if self._testMethodName!='test_immediate_retry_without_poll':
            self.p.submit(self.arm, payload)

    def wait_probe(self):
        until = monotonic()+3
        while self.dsp.probe is None:
            if monotonic() >= until:
                self.fail('no DMA barrier')
            sleep(0.001)

    def test_unconsumed_rx_blocks_decode_before_dma(self):
        # IRQ W1C alone cannot retire the pending RX descriptor.
        pack_into('<I', self.arm.mem[RING], 0x54, 1)
        with self.assertRaisesRegex(ValueError, 'unconsumed RX'):
            self.dsp.issue(0x803, 12)
        self.assertIsNone(self.dsp.job)
        self.assertTrue(self.dsp.failed)
        self.assertEqual(self.p.foot.size, PIXELS)
        self.assertFalse(any(self.p.map))
        self.assertNotIn(DEST, self.arm.writes)

    def test_preemption_and_order(self):
        notified = []
        def rear(*args):
            self.assertEqual(self.arm.thread, get_ident())
            self.assertFalse(self.dsp.job.done())
            self.assertEqual(self.arm.mem_read(DEST,4), bytes(4))
            notified.append(args)
        self.dsp.issue(0x803, 12, rear)
        self.wait_probe()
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

    def assert_damaged_handoff(self,addr,mode):
        self.dsp.issue(0x803,12)
        self.dsp.job.result(3)
        write=self.arm.mem_write
        def inject(target,payload):
            if target!=addr:
                return write(target,payload)
            if mode=='drop':
                return
            if mode=='flip':
                return write(target,payload[:-1]+bytes([payload[-1]^1]))
            write(target,payload)
            self.opts.pa+=4096
        self.arm.mem_write=inject
        with self.assertRaises(ValueError):
            self.dsp.poll()
        self.assertTrue(self.dsp.failed)
        if addr==DEST:
            self.assertNotIn(RING,self.arm.writes)
        self.assertIsNone(self.p.published)
        self.assertEqual(self.arm.mem_read(TOKEN+16,16),bytes(16))
        self.dsp.close()
        with self.assertRaisesRegex(RuntimeError,'arena'):
            self.contender()

    def test_arm_rx_arrives_while_copying_surface(self):
        self.dsp.issue(0x803, 12)
        self.dsp.job.result(3)
        write = self.arm.mem_write
        def inject(target, data):
            write(target, data)
            if target == DEST:
                pack_into('<I', self.arm.mem[RING], 0x54, 2)
        self.arm.mem_write = inject
        with self.assertRaises(ValueError):
            self.dsp.poll()
        self.assertNotIn(RING, self.arm.writes)
        self.assertEqual(self.arm.mem_read(RING+0x54,4), pack('<I', 2))
        self.assertTrue(self.dsp.failed)
        self.dsp.close()
        with self.assertRaisesRegex(RuntimeError, 'arena'):
            self.contender()

    def test_stale_boot_acknowledgment(self):
        arm = Arm()
        arm.mem[BASE][0x804:0x808] = b'busy'
        opts = SimpleNamespace(pa=RING, surface=Surface(), current_tag=0x802, fault=None)
        arm.mem_write = lambda address, data: None
        with self.assertRaisesRegex(ValueError, 'alive'):
            temp = Independent(opts, arm, worker, BASE, 4096)
            self.addCleanup(temp.close)
        self.assertIsNone(opts.arena)
        with self.assertRaisesRegex(RuntimeError, 'arena'):
            Independent(opts, arm, worker, BASE, 4096)

    def test_short_queue_never_reaches_control_worker(self):
        self.opts.current_tag = 0x804
        read = self.arm.mem_read
        self.arm.mem_read = lambda addr, n: read(addr, n-1 if addr==RING else n)
        with self.assertRaises(ValueError):
            self.dsp.send(0x804)
        self.assertNotIn(RING, self.arm.writes)
        self.assertTrue(self.dsp.failed)
        self.assertEqual(len(self.dsp.mem.ring), 65536)

    def test_boot_image_must_be_complete_before_starting_worker(self):
        arm = Arm()
        read = arm.mem_read
        arm.mem_read = lambda addr, n: read(addr, n-1 if addr==BASE else n)
        opts = SimpleNamespace(pa=RING, surface=Surface())
        with self.assertRaisesRegex(ValueError, 'short DSP boot image'):
            Independent(opts, arm, worker, BASE, 4096)
        self.assertFalse(hasattr(opts, 'worker'))

    def test_short_output_snapshot_fails_before_dma(self):
        read = self.arm.mem_read
        self.arm.mem_read = lambda addr, n: read(addr, n-1 if addr==DEST else n)
        with self.assertRaisesRegex(ValueError, 'short ARM'):
            self.dsp.issue(0x803, 12)
        self.assertTrue(self.dsp.failed)
        self.assertIsNone(self.dsp.job)

    def test_queue_address_pinned_independently_of_both_options(self):
        self.dsp.mem.pa = self.opts.pa = RING + 4096
        with self.assertRaisesRegex(ValueError, 'mapping'):
            self.dsp.issue(0x803, 12)
        self.assertTrue(self.dsp.failed)
        self.assertIsNone(self.dsp.job)

    def assert_late_delivery(self,mode):
        if mode=='promote':
            self.opts.fault='status'
        self.dsp.issue(0x803,12)
        self.dsp.job.result(3)
        self.assertEqual(self.dsp.poll()[0],0x42)
        if mode=='pixel':
            self.arm.block(DEST+PIXELS-1,1)[0]^=1
        elif mode=='promote':
            self.arm.block(RING+0x1104,1)[0]=0
        elif mode=='payload':
            self.arm.block(RING+0x112f,1)[0]^=1
        elif mode=='lease':
            self.p.generation+=1
        else:
            self.fail(mode)
        reply=self.arm.mem_read(RING+0x1100,48)
        with self.assertRaisesRegex(ValueError,'worker result'):
            self.p.complete(self.arm,reply)
        self.assertTrue(self.p.quarantined)
        self.assertIsNone(self.p.pending)
        self.assertIsNone(self.p.published)
        self.assertEqual(self.arm.mem_read(TOKEN+16,16),bytes(16))
        self.dsp.close()
        with self.assertRaisesRegex(RuntimeError,'arena'):
            self.contender()

    def test_pixel_changed_between_poll_and_delivery(self):
        self.assert_late_delivery('pixel')

    def test_error_changed_between_poll_and_delivery(self):
        self.assert_late_delivery('promote')

    def test_payload_changed_between_poll_and_delivery(self):
        self.assert_late_delivery('payload')

    def test_generation_changed_between_poll_and_delivery(self):
        self.assert_late_delivery('lease')

    def test_handback_surface_drop(self):
        self.assert_damaged_handoff(DEST,'drop')

    def test_handback_surface_last_byte(self):
        self.assert_damaged_handoff(DEST,'flip')

    def test_handback_ring_drop(self):
        self.assert_damaged_handoff(RING,'drop')

    def test_handback_ring_last_byte(self):
        self.assert_damaged_handoff(RING,'flip')

    def test_handback_ring_remapped_on_write(self):
        self.assert_damaged_handoff(RING,'remap')

    def test_immediate_retry_without_poll(self):
        from oasis_surface import ROTATING
        p = self.p
        reply = bytearray(48)
        pack_into('<H',reply,0,0x4803)
        pack_into('<HH',reply,10,800,480)
        pack_into('<I',reply,24,32)
        for seq in range(1,5):
            token = TOKEN+32*((seq-1) & 1)
            self.arm.mem_write(token, pack('<8I',ROTATING,seq,START,32,0,0,0,0))
            if seq > 1:
                with self.assertRaises(ValueError):
                    p.check_return(self.arm)
                self.arm.mem_write(p.published,bytes(32))
                p.check_return(self.arm)
                # Model stock receive() consuming the previous descriptor.
                self.assertEqual(self.arm.mem_read(RING+0x54,4),pack('<I',1))
                self.arm.mem_write(RING+0x54,bytes(4))
            p.submit(self.arm,self.payload)
            self.dsp.issue(0x803,seq)
            self.dsp.job.result(3)
            self.assertEqual(self.dsp.poll()[1],seq)
            item = p.complete(self.arm,reply)
            p.acknowledge(self.arm)
            self.assertTrue(item['fenced'])
            self.assertEqual(p.published,token)
        self.arm.mem_write(token,bytes(32))
        p.check_return(self.arm)
        self.assertEqual(p.retired,4)

    def test_dirty_inactive_token(self):
        from oasis_surface import ROTATING
        self.arm.mem_write(TOKEN, pack('<8I',ROTATING,1,START,32,0,0,0,0))
        self.arm.mem_write(TOKEN+32,b'x')
        with self.assertRaises(ValueError):
            Surface().submit(self.arm,self.payload)

    def test_receive_error_but_no_pixels(self):
        self.opts.fault = 'status'
        self.dsp.issue(0x803, 12)
        self.dsp.job.result(3)
        self.assertEqual(self.dsp.poll()[0],0x42)
        self.assertEqual(self.arm.writes,[TOKEN,RING])
        item = self.p.complete(self.arm,self.arm.mem_read(RING+0x1100,48))
        self.p.acknowledge(self.arm)
        self.assertEqual(item['status'],1)
        self.assertFalse(item['fenced'])
        self.assertIsNone(self.p.published)
        self.assertEqual(self.arm.mem_read(DEST,4),bytes(4))

    def test_interrupt_barrier(self):
        queued = [1]
        notices = []
        def irq(*args):
            notices.append(args)
            return lambda: not queued
        self.dsp.issue(0x803, 12, irq)
        self.wait_probe()
        self.assertIsNone(self.dsp.poll())
        self.assertEqual(len(notices), 1)
        self.assertIsNone(self.dsp.poll())
        self.assertFalse(self.dsp.job.done())
        self.assertEqual(self.arm.writes,[TOKEN])
        queued.clear()
        ready = self.dsp.poll()
        if ready is None:
            self.dsp.job.result(3)
            ready = self.dsp.poll()
        self.assertEqual(ready[0],0x42)
        self.assertEqual(len(notices), 1)

    def test_only_owner_can_close_dma_lease(self):
        from concurrent.futures import ThreadPoolExecutor
        self.dsp.issue(0x803, 12, lambda *_: self.fail('abandoned callback'))
        self.wait_probe()
        with ThreadPoolExecutor(max_workers=1) as pool:
            with self.assertRaisesRegex(RuntimeError, 'owner'):
                pool.submit(self.dsp.close).result(3)
        self.assertFalse(self.dsp.closed)
        self.assertFalse(self.dsp.resume.is_set())
        self.assertIsNotNone(self.opts.arena)
        self.dsp.close()
        self.assertIsNone(self.opts.arena)
        self.assertEqual(self.arm.writes, [TOKEN])

    def contender(self):
        opts=SimpleNamespace(pa=RING,surface=Surface(),current_tag=0x802,fault=None)
        other=Independent(opts,self.arm,worker,BASE,4096)
        self.addCleanup(other.close)
        return other

    def test_no_second_worker_during_lease_or_after_abandoned_job(self):
        self.dsp.issue(0x803,12,lambda *_:None)
        self.wait_probe()
        with self.assertRaisesRegex(RuntimeError,'arena'):
            self.contender()
        self.dsp.close()
        with self.assertRaisesRegex(RuntimeError,'arena'):
            self.contender()
        self.assertEqual(self.arm.writes,[TOKEN])

    def test_restart_only_after_retirement_and_join(self):
        self.test_preemption_and_order()
        with self.assertRaisesRegex(RuntimeError,'arena'):
            self.contender()
        self.dsp.close()
        for i in range(4):
            other=self.contender()
            self.assertEqual(other.send(0x802),0x42)
            other.close()

    def test_no_reopen_after_reply_without_irq(self):
        self.dsp.issue(0x803,12)
        self.dsp.job.result(3)
        self.dsp.poll()
        self.dsp.close()
        with self.assertRaisesRegex(RuntimeError,'arena'):
            self.contender()

    def test_identical_bytes_in_relocated_queue_are_not_ownership(self):
        self.dsp.issue(0x803,12)
        self.dsp.job.result(3)
        self.arm.mem[RING+65536]=bytearray(self.arm.mem[RING])
        self.opts.pa=RING+65536
        self.arm.writes.clear()
        with self.assertRaises((ValueError,RuntimeError)):
            self.dsp.poll()
        self.assertEqual(self.arm.writes,[])
        self.dsp.close()
        with self.assertRaisesRegex(RuntimeError,'arena'):
            self.contender()

    def test_stale_generation_cannot_publish_matching_bytes(self):
        self.dsp.issue(0x803,12)
        self.dsp.job.result(3)
        self.p.generation+=1
        self.arm.writes.clear()
        with self.assertRaises(ValueError):
            self.dsp.poll()
        self.assertEqual(self.arm.writes,[])

    def test_replaced_shadow_must_not_publish_or_clear_successor(self):
        self.dsp.issue(0x803,12)
        self.dsp.job.result(3)
        self.arm.writes.clear()
        successor = self.opts.arena = object()
        with self.assertRaises(RuntimeError):
            self.dsp.poll()
        self.assertEqual(self.arm.writes,[])
        self.dsp.close()
        self.assertIs(self.opts.arena,successor)

    def test_shutdown_mapping_change_quarantines_even_if_idle(self):
        self.test_preemption_and_order()
        def retiring(options, shadow):
            try:
                yield from worker(options, shadow)
            finally:
                options.pa += 65536
        self.dsp.close()
        opts=SimpleNamespace(pa=RING,surface=Surface(),current_tag=0x802,fault=None)
        other=Independent(opts,self.arm,retiring,BASE,4096)
        other.close()
        with self.assertRaisesRegex(RuntimeError,'arena'):
            self.contender()

    def test_substituting_surface_cannot_clear_the_lease(self):
        self.opts.surface=Surface()
        with self.assertRaises(RuntimeError):
            self.dsp.poll()
        self.dsp.close()
        with self.assertRaisesRegex(RuntimeError,'arena'):
            self.contender()

    def test_factory_failure_does_not_retain_shadow(self):
        cpu=Arm()
        opts=SimpleNamespace(pa=RING,surface=Surface(),current_tag=0x802)
        def failed(options, mem):
            raise MemoryError('setup')
        with self.assertRaisesRegex(MemoryError,'setup'):
            Independent(opts,cpu,failed,BASE,4096)
        self.assertIsNone(getattr(opts,'arena',None))
        with self.assertRaisesRegex(RuntimeError,'arena'):
            Independent(opts,cpu,worker,BASE,4096)

    def test_executor_failure_does_not_retain_shadow(self):
        from unittest.mock import patch
        cpu=Arm()
        opts=SimpleNamespace(pa=RING,surface=Surface(),current_tag=0x802)
        with patch('oasis_async.ThreadPoolExecutor', side_effect=MemoryError('executor')):
            with self.assertRaisesRegex(MemoryError,'executor'):
                Independent(opts,cpu,worker,BASE,4096)
        self.assertIsNone(getattr(opts,'arena',None))
        with self.assertRaisesRegex(RuntimeError,'arena'):
            Independent(opts,cpu,worker,BASE,4096)

    def test_failed_boot_keeps_original_claim(self):
        cpu=Arm()
        opts=SimpleNamespace(pa=RING,surface=Surface(),current_tag=0x802,fault=None)
        def broken(opts,shadow):
            yield 1
        with self.assertRaisesRegex(ValueError,'alive'):
            Independent(opts,cpu,broken,BASE,4096)
        with self.assertRaisesRegex(RuntimeError,'arena'):
            Independent(opts,cpu,worker,BASE,4096)

    def test_shutdown_in_dma(self):
        self.dsp.issue(0x803, 12, lambda *_: self.fail('abandoned callback'))
        self.wait_probe()
        self.dsp.close()
        self.assertEqual(self.arm.writes,[TOKEN])
        self.assertIsNone(self.opts.arena)

    def test_shutdown_reports_unpolled_fault_after_worker_stops(self):
        self.opts.fault = 'exception'
        self.dsp.issue(0x803, 12, lambda *_: self.fail('abandoned callback'))
        self.wait_probe()
        job = self.dsp.job
        with self.assertRaisesRegex(ValueError, 'fault'):
            self.dsp.close()
        self.assertTrue(job.done())
        self.assertIsNone(self.opts.arena)
        self.assertIsNone(self.dsp.mem)
        self.assertIsNone(self.dsp.original)
        self.assertEqual(self.arm.writes, [TOKEN])
        self.dsp.close()

    def test_nested_poll_cannot_invoke_same_probe_twice(self):
        calls=[]
        def nested(*args):
            calls.append(args)
            if len(calls)==1:
                self.assertIsNone(self.dsp.poll())
        self.dsp.issue(0x803,12,nested)
        self.wait_probe()
        self.dsp.poll()
        self.assertEqual(len(calls),1)

    def test_close_from_probe_does_not_resurrect_barrier(self):
        def stop(*args):
            self.dsp.close()
            return lambda:self.fail('callback after close')
        self.dsp.issue(0x803,12,stop)
        self.wait_probe()
        self.assertIsNone(self.dsp.poll())
        self.assertIsNone(self.dsp.arm_window)
        self.assertEqual(self.arm.writes,[TOKEN])
        with self.assertRaisesRegex(RuntimeError,'arena'):
            self.contender()

    def test_close_from_barrier_never_reads_retired_job(self):
        def stop():
            self.dsp.close()
            return False
        self.dsp.issue(0x803,12,lambda *_:stop)
        self.wait_probe()
        self.assertIsNone(self.dsp.poll())
        self.assertIsNone(self.dsp.arm_window)
        self.assertIsNone(self.dsp.job)
        self.assertEqual(self.arm.writes,[TOKEN])

    def test_bus_owner_recheck_after_nested_operation(self):
        def moved(cpu):
            self.assertIs(cpu,self.arm)
            raise ValueError('changed ARM bus mapping')
        self.dsp.issue(0x803,12)
        self.dsp.job.result(3)
        with self.assertRaisesRegex(ValueError,'ARM bus mapping'):
            self.dsp.poll(moved)
        with self.assertRaises(RuntimeError):
            self.dsp.poll()
        self.assertEqual(self.arm.writes,[TOKEN])

    def test_cancel_from_probe(self):
        def cancel(*args):
            raise ValueError('cancel handoff')
        self.dsp.issue(0x803, 12, cancel)
        self.wait_probe()
        with self.assertRaisesRegex(ValueError, 'cancel handoff'):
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


for mode in [RING, START, DEST, TOKEN, 'partial', 'worker-input', 'spill', 'worker-token', 'sequence', 'duplicate', 'overrun']:
    setattr(Handoff,'test_conflict_'+str(mode),conflict(mode))

if __name__ == '__main__':
    unittest.main()
