"""PC mailbox boundaries with the actual independent worker and an in-memory DSP double."""
from struct import pack
from types import SimpleNamespace
import unittest
import test_oasis_async as fake
from oasis_guest_core import DspMixin


class Bus:
    def write_mmio(self,*args):
        pass

    def poll_devices(self,cpu):
        pass

    def clock_ticks(self):
        return 123


class Mailbox(DspMixin,Bus):
    independent=True

    def wr(self,reg,value):
        self.write_mmio(self.cpu,reg,4,value,(0x48094000,))

    def receive(self):
        return self.read_mmio(self.cpu,0x44,4,(0x48094000,))


class Mail(unittest.TestCase):
    def setUp(self):
        m=self.m=Mailbox()
        m.enabled=4
        m.cpu=fake.Arm()
        s=fake.Surface()
        m.queue_pa=fake.RING
        m.options=SimpleNamespace(current_tag=0x803, surface=s, pa=fake.RING,
                                  fault=None, pictures=[], drop_fence=None)
        m.session=fake.Independent(m.options,m.cpu,fake.worker,fake.BASE,4096)
        self.addCleanup(m.close_dsp)
        m.cpu.mem_write(fake.TOKEN,pack('<8I',fake.REQUEST,1,fake.START,32,0,0,0,0))
        cmd=pack('<16I',0x803,fake.DEST,0,fake.START,32,*([0]*6),1600,0,0,0,0)
        s.submit(m.cpu,cmd)
        m.session.issue(0x803,10)
        m.session.job.result(timeout=3)
        if self._testMethodName=='test_remap_before_poll_cannot_publish':
            return
        self.assertTrue(m._service_dsp(m.cpu))
        self.assertTrue(m.irq_pending())
        self.assertIsNotNone(s.pending)

    def test_remap_before_poll_cannot_publish(self):
        m=self.m
        before=list(m.cpu.writes)
        m.queue_pa+=65536
        with self.assertRaisesRegex(ValueError,'queue owner'):
            m._service_dsp(m.cpu)
        self.assertEqual(before,m.cpu.writes)
        self.assertFalse(m.pending)
        self.assertIsNotNone(m.session.job)
        m.queue_pa=fake.RING
        with self.assertRaisesRegex(ValueError,'queue owner'):
            m._service_dsp(m.cpu)

    def test_different_queue_before_post_never_read(self):
        m=self.m
        m.receive()
        self.retire()
        reads=[]
        m.queue_entry=lambda *a: reads.append(a) or (0x803,0,0)
        m.queue_pa+=65536
        with self.assertRaisesRegex(ValueError,'queue owner'):
            m.wr(0x40,0x803)
        self.assertFalse(reads)
        self.assertTrue(m.session.failed)

    def test_decode_irq_not_overwritten_by_control_after_read(self):
        m=self.m
        self.assertEqual(m.receive(),0x42)
        m.cpu.mem_write(fake.RING+0x1c,pack('<I',0x68))
        m.cpu.mem_write(fake.RING+0x68,pack('<3I',0x804,2,fake.RING+0xc68))
        with self.assertRaisesRegex(ValueError,'pending decode IRQ'):
            m.wr(0x40,0x804)
        self.assertEqual(m.options.current_tag,0x803)
        self.assertIsNone(m.reply)
        self.retire()

    def test_early_clear_does_not_silently_lose_unread_irq(self):
        m=self.m
        with self.assertRaisesRegex(ValueError,'unread decode'):
            m.wr(0x100,4)
        self.assertTrue(m.irq_pending())
        self.assertEqual(m.receive(),0x42)
        self.retire()

    def test_remap_during_pending_irq_no_fence(self):
        m=self.m
        self.assertEqual(m.receive(),0x42)
        m.queue_pa+=65536
        with self.assertRaisesRegex(ValueError,'IRQ ownership'):
            m.wr(0x100,4)
        self.assertEqual(m.acknowledged,0)
        self.assertEqual(m.cpu.mem_read(fake.TOKEN+16,16),bytes(16))
        self.assertTrue(m.irq_pending())

    def test_surface_swap_does_not_consume_original_response(self):
        m=self.m
        self.assertEqual(m.receive(),0x42)
        m.options.surface=fake.Surface()
        with self.assertRaisesRegex(ValueError,'IRQ ownership'):
            m.wr(0x100,4)
        self.assertEqual(m.acknowledged,0)
        self.assertIsNotNone(m.session.surface.pending)
        self.assertFalse(m.options.pictures[0]['fenced'])

    def test_reset_before_word_must_preserve_pending(self):
        m=self.m
        owner=m.session
        with self.assertRaisesRegex(ValueError,'reset'):
            m.wr(0x10,2)
        self.assertIs(m.session,owner)
        self.assertTrue(m.irq_pending())
        self.assertEqual(m.receive(),0x42)
        self.retire()

    def test_reset_after_read_must_preserve_pending(self):
        m=self.m
        self.assertEqual(m.receive(),0x42)
        with self.assertRaisesRegex(ValueError,'reset'):
            m.wr(0x10,2)
        self.assertTrue(m.irq_pending())
        self.retire()

    def test_mmu_reset_before_clear_must_preserve_tlb(self):
        m=self.m
        m.tlb=[(1,2,3)]
        with self.assertRaisesRegex(ValueError,'reset'):
            m.write_mmio(m.cpu,0x10,4,2,(0x5d000000,))
        self.assertEqual(m.tlb,[(1,2,3)])
        self.assertEqual(m.receive(),0x42)
        self.retire()
        m.write_mmio(m.cpu,0x10,4,2,(0x5d000000,))
        self.assertEqual(m.tlb,[])

    def test_reset_checks_published_token_before_teardown(self):
        m=self.m
        self.assertEqual(m.receive(),0x42)
        m.wr(0x100,4)
        with self.assertRaisesRegex(ValueError,'reset'):
            m.wr(0x10,2)
        self.assertEqual(m.options.surface.retired,0)
        m.cpu.mem_write(fake.TOKEN,bytes(32))
        m.wr(0x10,2)
        self.assertEqual(m.options.surface.retired,1)
        self.assertIsNone(m.session)
        self.assertFalse(m.irq_pending())

    def test_idle_mmu_reset_requires_new_verified_boot(self):
        m=self.m
        self.assertEqual(m.receive(),0x42)
        self.retire()
        m.tlb=[(1,2,3)]
        m.write_mmio(m.cpu,0x10,4,2,(0x5d000000,))
        self.assertEqual(m.tlb,[])
        # Even a matching-looking rewrite cannot authorize the old worker.
        m.tlb.append((1,2,3))
        reads=[]
        m.queue_entry=lambda *args: reads.append(args) or (0x803,0,0)
        with self.assertRaisesRegex(ValueError,'invalidated DSP boot'):
            m.wr(0x40,1)
        self.assertEqual(reads,[])
        self.assertEqual(m.options.surface.retired,1)
        m.wr(0x10,2)
        self.assertIsNone(m.session)
        m.wr(0x40,fake.RING)
        self.assertEqual(m.queue_pa,fake.RING)

    def test_late_load_cannot_rebind_a_decode(self):
        m=self.m
        m.tlb=[(1,2,3)]
        bank=SimpleNamespace(read=lambda offset,size: 0)
        for reg,size,value in ((0x54,4,1),(0x54,4,3),(0x54,1,1)):
            with self.assertRaisesRegex(ValueError,'unverified TLB load'):
                m.write_mmio(m.cpu,reg,size,value,(0x5d000000,None,bank))
            self.assertEqual(m.tlb,[(1,2,3)])
            self.assertTrue(m.pending)
        m.receive()
        self.retire()

    def test_rearm_only_after_verified_image_queue_and_tlb(self):
        from dsp_boot17 import BRIDGE
        from oasis_stock_core import image
        from unittest.mock import patch
        if not BRIDGE.is_file():
            self.skipTest('local .061 Bridge image required')
        m=self.m
        m.receive()
        self.retire()
        m.tlb=[]
        m.write_mmio(m.cpu,0x10,4,2,(0x5d000000,))
        m.wr(0x10,2)
        m.wr(0x40,fake.RING)
        m.cpu.mem[fake.BASE]=image(BRIDGE)
        m.cpu.mem_write(fake.BASE+0x800,pack('<I',0xabcd5678))
        m.options.ticks=1000
        m.options.video_guest=True
        m.contains_ram=lambda pa,n: pa==fake.RING and n==65536
        m.tlb=[(0x4809400e,0x48094040,0),(fake.RING|13,fake.RING|0x1c0,16)]
        m.cpu.mem[fake.BASE][0x900]^=1
        with self.assertRaisesRegex(ValueError,'unrecognized guest image'):
            m.poll_devices(m.cpu)
        self.assertTrue(m.invalid_boot84)
        m.cpu.mem[fake.BASE][0x900]^=1
        m.cpu.mem_write(fake.RING+0x38,pack('<II',fake.RING+65536,0x48094000))
        with self.assertRaisesRegex(ValueError,'queue descriptor'):
            m.poll_devices(m.cpu)
        self.assertTrue(m.invalid_boot84)
        m.cpu.mem_write(fake.RING+0x38,pack('<II',fake.RING,0x48094000))
        with self.assertRaisesRegex(ValueError,'unverified boot TLB'):
            m.poll_devices(m.cpu)
        self.assertTrue(m.invalid_boot84)
        self.assertIsNone(m.session)
        for i in range(4):
            addr=fake.BASE+(i<<20)
            m.tlb.append((addr|12,addr|64,(i+2)<<4))
        # Slot 1 overwritten after six correct loads must not arm a worker.
        m.tlb.append((fake.RING|13,(fake.RING+65536)|0x1c0,16))
        with self.assertRaisesRegex(ValueError,'unverified boot TLB'):
            m.poll_devices(m.cpu)
        self.assertIsNone(m.session)
        self.assertTrue(m.invalid_boot84)
        m.tlb.pop()
        with patch('oasis_guest_core.execute',fake.worker):
            m.poll_devices(m.cpu)
        self.assertFalse(m.invalid_boot84)
        self.assertIsNotNone(m.session)
        self.assertFalse(m.session.failed)

    def test_lost_shadow_at_irq_is_fatal(self):
        m=self.m
        self.assertEqual(m.receive(),0x42)
        original=m.options.arena
        m.options.arena=bytearray()
        with self.assertRaisesRegex(ValueError,'queue owner'):
            m.wr(0x100,4)
        m.options.arena=original
        with self.assertRaisesRegex(ValueError,'ownership|queue owner'):
            m.wr(0x100,4)
        self.assertTrue(m.session.failed)
        self.assertTrue(m.irq_pending())
        self.assertEqual(m.cpu.mem_read(fake.TOKEN+16,16),bytes(16))

    def test_shadow_change_on_output_read_does_not_publish(self):
        m=self.m
        self.assertEqual(m.receive(),0x42)
        read=m.cpu.mem_read
        def changed(addr,size):
            data=read(addr,size)
            if addr==fake.DEST:
                m.options.arena=bytearray()
            return data
        m.cpu.mem_read=changed
        with self.assertRaisesRegex(ValueError,'queue owner'):
            m.wr(0x100,4)
        self.assertEqual(m.acknowledged,0)
        self.assertTrue(m.options.surface.quarantined)
        self.assertEqual(read(fake.TOKEN+16,16),bytes(16))

    def test_lost_owner_during_reset_return_preserves_mapping(self):
        m=self.m
        self.assertEqual(m.receive(),0x42)
        m.wr(0x100,4)
        m.cpu.mem_write(fake.TOKEN,bytes(32))
        read=m.cpu.mem_read
        m.tlb=[(1,2,3)]
        def changed(addr,size):
            data=read(addr,size)
            if addr==fake.TOKEN:
                m.options.arena=bytearray()
            return data
        m.cpu.mem_read=changed
        with self.assertRaisesRegex(ValueError,'reset'):
            m.write_mmio(m.cpu,0x10,4,2,(0x5d000000,))
        self.assertEqual(m.tlb,[(1,2,3)])
        self.assertTrue(m.session.failed)
        self.assertEqual(m.options.surface.retired,0)

    def test_normal_and_duplicate_clear(self):
        self.assertEqual(self.m.receive(),0x42)
        self.retire()

    def retire(self):
        m=self.m
        self.assertTrue(m.irq_pending())
        self.assertFalse(m.options.pictures[0]['fenced'])
        m.wr(0x100,4)
        self.assertFalse(m.irq_pending())
        self.assertEqual(m.cpu.mem_read(fake.TOKEN+16,4),pack('<I',fake.DONE))
        m.wr(0x100,4)
        self.assertEqual((m.received,m.acknowledged),(1,1))
        self.assertEqual(m.options.pictures[0]['irq_ack'],123)
        m.cpu.mem_write(fake.TOKEN,bytes(32))
        m.options.surface.check_return(m.cpu)
        self.assertEqual(m.options.surface.retired,1)
