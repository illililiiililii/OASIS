"""Adversarial PC-only output lease checks, without firmware or a phone."""
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from oasis_surface import START, REQUEST, DONE, PIXELS, Surface


class Ram:
    def __init__(self):
        self.data = bytearray(2**21)

    def mem_read(self, addr, n):
        return self.data[addr-START:addr-START+n]

    def mem_write(self, addr, data):
        self.data[addr-START:addr-START+len(data)] = data


class LeaseTest(unittest.TestCase):
    def setUp(self):
        self.ram = Ram()
        self.dst = START+524288
        self.token = self.dst+PIXELS
        self.surface = Surface()
        self.request = bytearray(64)
        struct.pack_into('<5I', self.request, 0, 0x803, self.dst, 0, START, 100)
        struct.pack_into('<I', self.request, 44, 1600)
        self.ram.mem_write(self.token, struct.pack('<8I', REQUEST,1,START,100,0,0,0,0))
        self.reply = bytearray(48)
        struct.pack_into('<H', self.reply, 0, 0x4803)
        struct.pack_into('<HH', self.reply, 10, 800,480)
        struct.pack_into('<I', self.reply, 24, 100)

    def start(self):
        self.surface.submit(self.ram, self.request)

    def finish(self, n=PIXELS, seal=True):
        s = self.surface
        s.dma(self.dst, n)
        if seal:
            s.seal()
        item = s.complete(self.ram, self.reply)
        self.assertFalse(item['fenced'])
        s.acknowledge(self.ram)
        return item['fenced']

    def test_replaced_generation_before_irq_cannot_publish(self):
        self.start()
        s=self.surface
        s.dma(self.dst, PIXELS)
        s.seal()
        item=s.complete(self.ram,self.reply)
        s.generation+=1
        s.acknowledge(self.ram)
        self.assertFalse(item['fenced'])
        self.assertEqual(self.ram.mem_read(self.token+16,16),bytes(16))
        with self.assertRaises(ValueError):
            s.restart()

    def test_lifetime(self):
        self.start()
        with self.assertRaises(ValueError):
            self.start()
        self.assertTrue(self.finish())
        self.assertEqual(self.ram.mem_read(self.token+16,16),struct.pack('<4I',DONE,1,self.dst,100))
        with self.assertRaises(ValueError):
            self.surface.acknowledge(self.ram)
        with self.assertRaises(ValueError):
            self.surface.check_return(self.ram)
        self.ram.mem_write(self.token, bytes(32))
        self.surface.check_return(self.ram)
        self.surface.check_return(self.ram)
        self.assertEqual(self.surface.retired,1)
        with self.assertRaises(ValueError):
            self.start()

    def test_no_submit_before_explicit_retirement(self):
        self.start()
        self.assertTrue(self.finish())
        self.ram.mem_write(self.token, struct.pack('<8I', REQUEST,2,START,100,0,0,0,0))
        with self.assertRaisesRegex(ValueError, 'overlapping'):
            self.start()
        self.assertEqual(self.surface.retired, 0)

    def test_dma_preflight_has_no_coverage_side_effects(self):
        self.start()
        check = self.surface.check_dma_rows
        check(self.dst, 1600, 480, 1600)
        check(self.token-1600, 1600, 480, -1600)
        for dst, pitch in [(self.dst, 1601), (self.token-1600, -1601),
                           (0xffffffff, 1), (0, -1)]:
            with self.assertRaises(ValueError):
                check(dst, 1600, 480, pitch)
        self.assertEqual(self.surface.dma_bytes, 0)
        self.assertEqual(self.surface.map.count(0), PIXELS)
        self.surface.seal()
        with self.assertRaises(ValueError):
            check(self.dst, 1, 1, 0)

    def test_missing_byte_despite_duplicate_writes(self):
        self.start()
        self.surface.dma(self.dst, PIXELS-1)
        self.assertFalse(self.finish(PIXELS-1))

    def test_unsealed(self):
        self.start()
        self.assertFalse(self.finish(seal=False))

    def test_invalid_dma_cannot_resize_native_bitmap(self):
        import ctypes
        self.start()
        s = self.surface
        s.dma(self.dst, 1)
        before = bytes(s.map)
        for address, size in ((self.dst, -1), (self.dst, 0), (-1, 1),
                              (0xffffffff, 2), (self.dst+PIXELS-1, 2)):
            with self.subTest(address=address, size=size), self.assertRaises(ValueError):
                s.dma(address, size)
            self.assertEqual(len(s.map), PIXELS)
            self.assertEqual(bytes(s.map), before)
            self.assertEqual(ctypes.addressof(ctypes.c_byte.from_buffer(s.map)), s.foot.written)
            self.assertEqual(s.dma_bytes, 1)
        s.dma(0xffffffff, 1)  # outside the output pool, checked by region()
        self.assertEqual(s.dma_bytes, 1)
        self.assertTrue(self.finish())

    def test_late_dma(self):
        self.start()
        self.surface.seal()
        with self.assertRaises(ValueError):
            self.surface.dma(self.dst, 4)

    def test_mutation(self):
        self.start()
        self.ram.mem_write(START, b"x")
        self.assertFalse(self.finish())

    def test_bad_reply(self):
        for field in [0,4,10,12,24]:
            with self.subTest(field=field):
                self.setUp()
                self.start()
                self.reply[field] ^= 1
                self.assertFalse(self.finish())

    def test_late_store(self):
        self.start()
        self.surface.foot.bad = 1
        self.assertFalse(self.finish())
        with self.assertRaises(ValueError):
            self.surface.begin(self.dst)

    def test_rejected_frame_never_returns_to_pool(self):
        for mode in ('lost', 'changed', 'write_error', 'read_error'):
            with self.subTest(mode=mode):
                self.setUp()
                self.start()
                s=self.surface
                s.dma(self.dst, PIXELS)
                s.seal()
                def fault(*args):
                    raise OSError('unmapped')
                if mode=='read_error':
                    self.ram.mem_read=fault
                    with self.assertRaises(OSError):
                        s.complete(self.ram,self.reply)
                else:
                    item=s.complete(self.ram,self.reply,drop=mode=='lost')
                    if mode=='changed':
                        self.ram.mem_write(self.dst,b'X')
                    if mode=='write_error':
                        self.ram.mem_write=fault
                        with self.assertRaises(OSError):
                            s.acknowledge(self.ram)
                    else:
                        s.acknowledge(self.ram)
                    self.assertFalse(item['fenced'])
                self.assertEqual(s.retired,0)
                for op in (s.check_idle,s.restart,self.start,lambda:s.begin(self.dst)):
                    with self.assertRaisesRegex(ValueError,'quarantined'):
                        op()

    def test_wrong_length_or_pitch(self):
        for off, value in ((16,0), (16,300*1024+1), (44,1599)):
            with self.subTest(offset=off, value=value):
                self.setUp()
                struct.pack_into('<I', self.request, off, value)
                with self.assertRaises(ValueError):
                    self.start()

    def test_changes_between_completion_and_irq_do_not_publish(self):
        for target in ("input", "output", "footprint"):
            with self.subTest(target=target):
                self.setUp()
                self.start()
                self.surface.dma(self.dst, PIXELS)
                self.surface.seal()
                item = self.surface.complete(self.ram, self.reply)
                if target == "footprint":
                    self.surface.foot.bad = 1
                else:
                    addr = START + 99 if target == "input" else self.token - 1
                    self.ram.mem_write(addr, b"x")
                self.surface.acknowledge(self.ram)
                self.assertFalse(item["fenced"])
                self.assertIsNone(self.surface.published)
                self.assertEqual(self.ram.mem_read(self.token + 16, 16), bytes(16))

    def test_rotating_peer_slot_must_stay_clear_until_irq(self):
        from oasis_surface import ROTATING
        for second in (False, True):
            for early in (False, True):
                with self.subTest(second=second, early=early):
                    self.setUp()
                    for seq in range(1, 2+int(second)):
                        addr = self.token + 32*(seq-1)
                        self.ram.mem_write(addr, struct.pack('<8I', ROTATING, seq, START,100,0,0,0,0))
                        self.start()
                        if seq == 1 and second:
                            self.assertTrue(self.finish())
                            self.ram.mem_write(addr, bytes(32))
                            self.surface.check_return(self.ram)
                    peer = self.token + 32*(seq & 1)
                    self.surface.dma(self.dst, PIXELS)
                    self.surface.seal()
                    if early:
                        self.ram.mem_write(peer+31, b'x')
                    item = self.surface.complete(self.ram, self.reply)
                    self.ram.mem_write(peer+31, bytes(1) if early else b'x')
                    self.surface.acknowledge(self.ram)
                    self.assertFalse(item['fenced'])
                    self.assertIsNone(self.surface.published)
                    self.assertEqual(self.ram.mem_read(addr+16,16), bytes(16))

    def test_changed_header_at_irq(self):
        self.start()
        self.surface.dma(self.dst, PIXELS)
        self.surface.seal()
        item = self.surface.complete(self.ram, self.reply)
        self.ram.mem_write(self.token, bytes(32))
        self.surface.acknowledge(self.ram)
        self.assertFalse(item['fenced'])

    def test_last_irq_not_sufficient(self):
        self.start()
        self.assertTrue(self.finish())
        self.ram.mem_write(self.token, bytes(32))
        self.surface.foot.bad=1
        with self.assertRaisesRegex(ValueError, 'late DSP'):
            self.surface.check_return(self.ram)
        self.assertEqual(self.surface.retired,0)
        self.assertEqual(self.surface.published,self.token)

    def test_owner_change_after_last_irq(self):
        self.start()
        self.assertTrue(self.finish())
        with self.assertRaisesRegex(ValueError, 'outstanding'):
            self.surface.check_idle()
        self.ram.mem_write(self.token,bytes(32))
        self.surface.check_return(self.ram)
        self.surface.check_idle()
        self.surface.foot.bad=1
        with self.assertRaisesRegex(ValueError,'late DSP'):
            self.surface.check_idle()

    def test_short_read_never_becomes_the_input_reference(self):
        read=self.ram.mem_read
        self.ram.mem_read=lambda addr,n:read(addr,n-1 if addr==START else n)
        with self.assertRaisesRegex(ValueError,'incomplete DSP input'):
            self.start()
        self.assertFalse(self.surface.active)
        self.assertEqual(self.surface.seq,0)
        self.ram.mem_read=read
        self.start()
        self.assertTrue(self.finish())

    def test_restart_guard_during_input_lease(self):
        for position in ('magic','header','payload'):
            with self.subTest(position=position):
                self.setUp()
                read=self.ram.mem_read
                calls=[]
                def interleave(addr,n):
                    if not calls and ('payload' if addr==START else 'magic' if n==4 else 'header')==position:
                        calls.append((addr,n))
                        with self.assertRaises(ValueError):
                            self.surface.restart()
                        with self.assertRaises(ValueError):
                            self.start()
                    return read(addr,n)
                self.ram.mem_read=interleave
                self.start()
                self.assertEqual(len(calls),1)
                self.assertEqual(self.surface.generation,0)
                self.assertTrue(self.finish())

    def test_stale_header_never_activates_output(self):
        for which in ('current','generation','peer','request'):
            with self.subTest(which=which):
                from oasis_surface import ROTATING
                self.setUp()
                if which=='peer':
                    self.ram.mem_write(self.token,struct.pack('<I',ROTATING))
                read=self.ram.mem_read
                def changed(addr,n):
                    if addr==START:
                        if which=='generation':
                            self.surface.generation+=1
                        elif which=='request':
                            self.request[44]^=1
                        else:
                            self.ram.mem_write(self.token+(32 if which=='peer' else 0),b'X')
                    return read(addr,n)
                self.ram.mem_read=changed
                with self.assertRaises(ValueError):
                    self.start()
                self.assertFalse(self.surface.active)
                self.assertEqual((self.surface.seq,self.surface.retired),(0,0))
                self.assertEqual(read(self.token+16,16),bytes(16))

    def test_owner_frozen_through_return_including_last_read(self):
        for key in ('generation','token','dest','seq'):
            for when in ('before','during'):
                with self.subTest(key=key,when=when):
                    self.setUp()
                    self.start()
                    self.assertTrue(self.finish())
                    self.ram.mem_write(self.token,bytes(32))
                    old=self.surface
                    read=self.ram.mem_read
                    def interrupted(addr,n):
                        setattr(old,key,getattr(old,key)+1)
                        return read(addr,n)
                    if when=='during':
                        self.ram.mem_read=interrupted
                    else:
                        interrupted(self.token,32)
                    with self.assertRaisesRegex(ValueError,'owner changed'):
                        old.check_return(self.ram)
                    self.assertEqual((old.published,old.retired),(self.token,0))
                    with self.assertRaises(ValueError):
                        old.restart()

    def test_failed_return_read_cannot_retire(self):
        for mode in ('short','late','nested'):
            with self.subTest(mode=mode):
                self.setUp()
                self.start()
                self.assertTrue(self.finish())
                self.ram.mem_write(self.token, bytes(32))
                read=self.ram.mem_read
                def interrupted(addr,n):
                    self.ram.mem_read=read
                    if mode=='short':
                        return bytes(31)
                    if mode=='late':
                        self.surface.foot.bad=1
                    if mode=='nested':
                        self.surface.check_return(self.ram)
                    return read(addr,n)
                self.ram.mem_read=interrupted
                with self.assertRaises(ValueError):
                    self.surface.check_return(self.ram)
                self.assertEqual(self.surface.retired,0)
                self.assertEqual(self.surface.published,self.token)
                with self.assertRaises(ValueError):
                    self.surface.restart()

    def test_completion_uses_private_evidence(self):
        from hashlib import sha256
        self.start()
        s=self.surface
        s.dma(self.dst,PIXELS)
        s.seal()
        rec=s.complete(self.ram,self.reply)
        self.ram.mem_write(self.dst,b'X')
        rec['packed_sha256']=sha256(self.ram.mem_read(self.dst,PIXELS)).hexdigest()
        s.acknowledge(self.ram)
        self.assertFalse(rec['fenced'])
        self.assertIsNone(s.published)
        self.assertTrue(s.quarantined)

    def test_missing_completion_write(self):
        self.start()
        self.ram.mem_write=lambda addr,data: None
        with self.assertRaises(ValueError):
            self.finish()
        self.assertTrue(self.surface.quarantined)
        self.assertIsNone(self.surface.published)

    def test_late_store_during_final_payload_read(self):
        self.start()
        s=self.surface
        s.dma(self.dst,PIXELS)
        s.seal()
        rec=s.complete(self.ram,self.reply)
        read=self.ram.mem_read
        def interrupted(addr,n):
            if addr==self.dst:
                s.foot.bad=1
            return read(addr,n)
        self.ram.mem_read=interrupted
        s.acknowledge(self.ram)
        self.assertFalse(rec['fenced'])
        self.assertEqual(read(self.token+16,16),bytes(16))

    def test_owner_transfer_during_irq_hash_cannot_publish(self):
        from oasis_surface import ROTATING
        for change in ('generation','peer','token','header'):
            with self.subTest(change=change):
                self.setUp()
                self.ram.mem_write(self.token,struct.pack('<I',ROTATING))
                self.start()
                s=self.surface
                s.dma(self.dst,PIXELS)
                s.seal()
                frame=s.complete(self.ram,self.reply)
                read=self.ram.mem_read
                def transfer(addr,n):
                    view=read(addr,n)
                    if addr==self.dst:
                        if change=='generation':
                            s.generation+=1
                        elif change=='peer':
                            self.ram.mem_write(self.token+32,b'R')
                        elif change=='token':
                            s.token+=32
                        else:
                            self.ram.mem_write(self.token,b'!')
                    return view
                self.ram.mem_read=transfer
                s.acknowledge(self.ram)
                self.assertFalse(frame['fenced'])
                self.assertIsNone(s.published)
                self.assertEqual(read(self.token+16,16),bytes(16))
                self.assertEqual(read(self.token+48,16),bytes(16))
                with self.assertRaises(ValueError):
                    s.restart()

    def test_overlap(self):
        struct.pack_into('<I',self.request,4,START+4)
        with self.assertRaises(ValueError):
            self.start()


if __name__ == "__main__":
    unittest.main()
