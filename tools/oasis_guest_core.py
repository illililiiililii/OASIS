"""Read-only media WinCE .061 boot bench, volatile eMMC writes only."""
import argparse
from pathlib import Path
import struct
from time import perf_counter_ns
from view_gd13my import WindowedRun, IgnoreViewerMessages, DISK_START_LBA
from tempfile import TemporaryDirectory
from queue import SimpleQueue
from threading import Event
from gd13my_mmio import ReadOnlyHsMmc
from dsp_boot17 import DIGEST
from hashlib import sha256

from oasis_stock_core import execute, BASE, SIZE


class DspMixin:
    independent = False
    session = None
    queue_pa = None
    reply = None
    pending = False
    enabled = 0
    acknowledged = 0
    received = 0

    def map_main_ram(self, start, size):
        # Bind the stock .061 video arena before loading any BIN records.
        # The guest retains its own layout. No DSP pointer comes from an AU.
        import ctypes
        import mmap
        from unicorn import UC_PROT_ALL
        lo, hi = 0x82800000, BASE
        if not start <= lo < hi <= start+size:
            return super().map_main_ram(start, size)
        if start < lo:
            super().map_main_ram(start, lo-start)
        arena = mmap.mmap(-1, hi-lo)
        self.video_arena = (ctypes.c_ubyte * (hi-lo)).from_buffer(arena)
        # Keep the anonymous allocation alive as long as either CPU can see it.
        self.cpu.oasis_arena = self.video_arena
        self.cpu.mem_map_ptr(lo, hi-lo, UC_PROT_ALL, ctypes.addressof(self.video_arena))
        if hi < start+size:
            super().map_main_ram(hi, start+size-hi)

    def attach_dsp(self, args, video=True):
        from argparse import Namespace
        self.options = Namespace(lib=args.lib, bridge=args.bridge, ticks=args.ticks,
                                 model=True, follow=True, explore=True, low=video,
                                 video_guest=video, transactions=[], tlb=[], pictures=[])
        self.options.arena = self.video_arena
        self.independent = bool(getattr(args, 'independent_dsp', False))
        self.async_probe = None
        if self.independent and not (video and getattr(args, 'stream23', False)):
            raise ValueError('independent DSP requires the PC stream observer')
        self.options.surface = None
        if video and getattr(args, 'stream23', False):
            from oasis_surface import Surface
            self.options.surface = Surface()
            self.options.drop_fence = getattr(args, 'drop_fence', None)
            self.options.interrupt = getattr(args, 'interrupt', None)
        self.tlb = self.options.tlb
        self.irq_controller.sources[26] = self
        self.irq_controller._irq_checks = None
        self.next_poll_units = 0

    def close_dsp(self):
        if self.session:
            self.session.close()
            self.session = None

    def queue_entry(self, offset, start):
        index = int.from_bytes(self.cpu.mem_read(self.queue_pa+offset, 4), 'little')
        if index not in range(start, start+48, 12):
            raise ValueError(('ring index', hex(index)))
        return struct.unpack('<III', self.cpu.mem_read(self.queue_pa+index, 12))

    def irq_pending(self):
        return bool(self.pending and self.enabled & 4)

    def read_mmio(self, cpu, offset, size, target):
        if target[0] == 0x48094000 and size == 4:
            if offset == 0x100:
                return 4 if self.pending else 0
            if offset == 0xc4:
                return int(self.reply is not None)
            if offset == 0x44 and self.reply is not None:
                value, self.reply = self.reply, None
                self.received += 1
                return value
        return super().read_mmio(cpu, offset, size, target)

    def _guard_queue85(self, cpu):
        # Bind bus reads and ARM publication to the worker's original ring.
        # Once inconsistent, restoring just the address must not revive it.
        owner = self.session
        if (owner.failed or owner.closed or cpu is not self.cpu or cpu is not owner.cpu or
                self.options is not owner.options or self.queue_pa != owner.mem.pa or
                self.queue_pa != self.options.pa or not owner.owns_shadow()):
            owner.failed = True
            raise ValueError('lost DSP queue owner')
        owner.check()

    def _lease_guard88(self, cpu):
        """The original ring and worker must survive guest memory callbacks."""
        if not self.independent:
            return None
        owner=self.session
        if owner is None:
            raise ValueError('missing DSP queue owner')
        def verify():
            if self.session is not owner:
                owner.failed=True
                raise ValueError('replaced DSP queue owner')
            self._guard_queue85(cpu)
        verify()
        return verify

    def _guard_reset84(self, cpu):
        # Keep the private ownership ledger intact on an out-of-order reset.
        # A read of the mailbox alone is not an IRQ clear or ARM return.
        owner = self.session
        if (owner.job is not None or owner.closed or owner.failed or
                cpu is not owner.cpu or self.options.surface is not owner.surface or
                self.queue_pa != self.options.pa or self.queue_pa != owner.mem.pa or
                (self.pending and self.options.current_tag == 0x803)):
            raise ValueError('reset with outstanding or changed DSP owner')
        proof = owner.surface
        try:
            verify=self._lease_guard88(cpu)
            if proof.published is not None:
                proof.check_return(cpu, verify)
                self.options.pictures[-1].update(released=self.clock_ticks(), release_at_reset=True)
            proof.check_idle()
        except ValueError as exc:
            raise ValueError('reset before verified surface return') from exc

    def write_mmio(self, cpu, offset, size, value, target):
        if (target[0] in (0x5d000000, 0x48094000) and size == 4 and
                offset == 0x10 and value & 2 and self.independent and self.session):
            if target[0] == 0x48094000 and self.session.job is not None:
                # Preserve the existing owner-thread join for an in-flight job.
                self.close_dsp()
                raise ValueError('reset while DSP owns the surface')
            self._guard_reset84(cpu)
        # The independent PC worker snapshots the validated .061 mapping.
        # Reject a load outside that contract before the bus mutates a slot.
        if (target[0] == 0x5d000000 and self.independent and offset == 0x54
                and value & 1 and (size != 4 or value != 1 or self.session is not None)):
            raise ValueError('unverified TLB load')
        if target[0] == 0x5d000000 and size == 4:
            if offset == 0x10 and value & 2:
                if self.independent and self.session is not None:
                    # This worker was created against the previous boot mapping.
                    # Keep teardown available but never fetch another descriptor.
                    self.invalid_boot84 = True
                self.tlb.clear()
            if offset == 0x54 and value == 1:
                bank = target[2]
                self.tlb.append((bank.read(0x58,4), bank.read(0x5c,4), bank.read(0x50,4)))
        if target[0] == 0x48094000 and size == 4:
            if self.options.surface is None:
                print('mail', hex(offset), hex(value), flush=True)
            if offset == 0x10 and value & 2:
                if self.session:
                    self.session.close()
                self.session = self.queue_pa = self.reply = None
                self.pending = False
                self.enabled = 0
            if offset == 0x104:
                self.enabled = value
            # Reading MAILBOX_MESSAGE1 consumes a word, not the output lease.
            # In the independent PC model the original decode still owns the
            # interrupt until W1C. Never let a control replace current_tag here.
            if self.independent and self.pending and self.options.current_tag == 0x803:
                if offset == 0x40:
                    raise ValueError('pending decode IRQ')
                if offset == 0x100 and value & 4:
                    if self.reply is not None:
                        raise ValueError('unread decode response')
                    if (self.session is None or self.session.closed or self.session.failed
                            or self.options.surface is not self.session.surface
                            or self.queue_pa != self.options.pa or self.queue_pa != self.session.mem.pa
                            or cpu is not self.session.cpu):
                        raise ValueError('changed decode IRQ ownership')
            if offset == 0x100 and value & 4:
                if self.pending and self.reply is None:
                    if self.options.current_tag == 0x803:
                        if self.options.surface:
                            self.options.surface.acknowledge(cpu, self._lease_guard88(cpu))
                        self.options.pictures[-1]['irq_ack'] = self.clock_ticks()
                    self.acknowledged += 1
                self.pending = False
            if offset == 0x40:
                if self.session is None:
                    self.queue_pa = value
                else:
                    if self.independent and getattr(self, 'invalid_boot84', False):
                        raise ValueError('invalidated DSP boot mapping')
                    if self.independent and self.session.job is not None:
                        raise ValueError('overlapping in-flight DSP transaction')
                    if self.reply is not None:
                        raise ValueError('pending response')
                    if self.independent:
                        self._guard_queue85(cpu)
                    tag, words, addr = self.queue_entry(0x1c, 0x68)
                    if not self.queue_pa <= addr < addr+words*2 <= self.queue_pa+65536:
                        raise ValueError('invalid command span')
                    if self.options.surface is None:
                        print('tx', hex(tag), words, hex(addr), flush=True)
                    proof = self.options.surface
                    legacy = None
                    if proof and tag == 0x802:
                        proof.restart()
                    if proof and tag == 0x803:
                        if words != 32 or self.pending:
                            raise ValueError('overlapping decode or invalid length')
                        # An immediate startup retry may fit between polls.
                        # The alternating PC token preserves the exact zeroes.
                        if proof.published is not None:
                            proof.check_return(cpu, self._lease_guard88(cpu))
                            self.options.pictures[-1].update(released=self.clock_ticks(), release_at_next_post=True)
                        proof.submit(cpu, bytes(cpu.mem_read(addr,64)))
                        started = self.clock_ticks()
                    elif tag == 0x803:
                        n = len(self.options.pictures)
                        dest, _, src, length = struct.unpack('<4I',cpu.mem_read(addr+4,16))
                        if (words != 32 or n >= 4 or length != len(self.options.access_units[n])
                                or not 0x83600000 <= src < src+length <= 0x83c00000
                                or not 0x83600000 <= dest < dest+768000 <= 0x83c00000
                                or not (src+length <= dest or dest+768000 <= src)
                                or bytes(cpu.mem_read(src,length)) != self.options.access_units[n]):
                            raise ValueError('unverified guest DMA request')
                        legacy = (dest, src, length, n)
                        started = self.clock_ticks()
                    self.options.current_tag = tag
                    if self.independent and tag == 0x803:
                        self.session.issue(value, started, self.async_probe)
                    else:
                        trace = getattr(self, "sync67", None) if tag == 0x803 else None
                        if trace:
                            trace.add(92, 3, 0, 0)
                        start_ns = perf_counter_ns()
                        try:
                            reply = self.session.send(value)
                        except Exception:
                            if trace:
                                trace.add(94, 3, 0, 0)
                            raise
                        elapsed_ns = perf_counter_ns() - start_ns
                        if trace:
                            trace.add(93, 3, 0, 0)
                        self._deliver(cpu, reply, started if tag == 0x803 else None, elapsed_ns, legacy)
        super().write_mmio(cpu, offset, size, value, target)

    def _deliver(self, cpu, reply, started, elapsed_ns, legacy=None):
        tag = self.options.current_tag
        proof = self.options.surface
        answer, count, va = self.queue_entry(0x4c, 0x1068)
        base = int.from_bytes(self.cpu.mem_read(self.queue_pa+8, 4),'little')
        if answer != tag | 0x4000 or not base <= va < va+2*count <= base+65536:
            raise ValueError(('invalid reply',hex(answer),count,hex(va)))
        if proof and tag == 0x803:
            if count < 24:
                raise ValueError('short decoder response')
            payload = bytes(cpu.mem_read(self.queue_pa+va-base,48))
            item = proof.complete(cpu,payload,proof.seq == self.options.drop_fence)
            item.update(submit=started, reply=self.clock_ticks(), host_dsp_ns=elapsed_ns,
                        token_pa=proof.token)
            self.options.pictures.append(item)
            if proof.seq <= 3 or proof.seq % 30 == 0:
                print('surface23', proof.seq, item['consumed'], item['missing'],
                      item['outside'], item['first_pc'], item['last_pc'], flush=True)
        elif tag == 0x803:
            payload = bytes(cpu.mem_read(self.queue_pa+va-base, 48))
            dest, src, length, n = legacy
            raw = bytes(cpu.mem_read(dest,768000))
            item = dict(submit=started, reply=self.clock_ticks(), output_pa=dest,
                        input_pa=src, size=length, consumed=int.from_bytes(payload[24:28],'little'),
                        fill_y=raw[1] if n == 0 else None,
                        black=raw == bytes((128,16))*384000,
                        packed=sha256(raw).hexdigest() == self.options.expected[n]['uyvy'])
            self.options.pictures.append(item)
            print('firmware surface', item, payload[:28].hex(), flush=True)
        if self.options.surface is None:
            print('firmware reply',hex(answer),count,hex(va-base),flush=True)
        self.reply = reply
        self.pending = True

    def _service_dsp(self, cpu):
        if self.independent and self.session and self.session.job:
            self._guard_queue85(cpu)
            ready = self.session.poll(self._guard_queue85)
            if ready is not None:
                self._deliver(cpu, *ready)
                return True
        return False

    def service_panel(self):
        if self.independent and getattr(self, "idle_blocked", False) and self._service_dsp(self.cpu):
            return True
        return super().service_panel()

    def poll_devices(self, cpu):
        self._service_dsp(cpu)
        super().poll_devices(cpu)
        if self.clock_ticks() > self.options.ticks or (not self.options.video_guest and self.acknowledged >= 2):
            cpu.emu_stop()
        proof = self.options.surface
        if proof and proof.published is not None and not any(cpu.mem_read(proof.published, 32)):
            proof.check_return(cpu, self._lease_guard88(cpu))
            self.options.pictures[-1]['released'] = self.clock_ticks()
        pa = self.queue_pa
        if not pa or self.session or bytes(cpu.mem_read(BASE+0x800,4)) != bytes.fromhex('7856cdab'):
            return
        loaded = bytearray(cpu.mem_read(BASE, SIZE))
        loaded[0x800:0x808] = bytes(8)
        if sha256(loaded).hexdigest() != DIGEST:
            raise ValueError('unrecognized guest image')
        if pa & 65535 or not self.contains_ram(pa,65536) or not 0x80000000 <= pa < 0x82800000:
            raise ValueError('queue PA')
        if struct.unpack('<II',cpu.mem_read(pa+0x38,8)) != (pa,0x48094000):
            raise ValueError('queue descriptor')
        expected = [(0x4809400e,0x48094040,0), (pa|13,pa|0x1c0,16)]
        for i in range(4):
            addr = BASE+(i<<20)
            expected.append((addr|12,addr|64,(i+2)<<4))
        if (self.tlb if self.independent else self.tlb[:6]) != expected:
            raise ValueError(('unverified boot TLB', len(self.tlb), self.tlb[:7]))
        self.options.pa = pa
        if self.independent:
            from oasis_async import Independent
            self.session = Independent(self.options, cpu, execute, BASE, SIZE)
            self.invalid_boot84 = False
        else:
            self.session = execute(self.options,cpu)
            next(self.session)
        print('alive',self.clock_ticks(),bytes(cpu.mem_read(BASE+0x800,8)).hex(),flush=True)


class Bench(DspMixin, WindowedRun):
    pass


def main(args):
    with args.disk.open('rb') as disk, TemporaryDirectory() as tmp:
        first = DISK_START_LBA
        card = ReadOnlyHsMmc(disk,first_lba=first,writable_lbas=(first,first+args.disk.stat().st_size//512))
        machine = Bench(args.image.read_bytes(),card,IgnoreViewerMessages(), SimpleQueue(),
                        Event(),Event(),Path(tmp)/'boot',display_mode=2,auto_calibrate=True)
        machine.attach_dsp(args, video=False)
        try:
            machine.run(instructions=0, seconds=300)
        finally:
            machine.close_dsp()
        irq = machine.irq_counts.get(26, 0)
        print('ticks', machine.clock_ticks(), 'IRQ26', irq, 'reads', machine.received,
              'acks', machine.acknowledged)
        print([x for x in bytes(machine.uart.output).splitlines() if b'DSP' in x or b'TDMB' in x][-6:])
        uart = bytes(machine.uart.output)
        if uart.count(b'ProcessVersionRsp::DSP Version major:6 minor:2 point:61') != 2 or b'DSP Version FAILED' in uart:
            raise RuntimeError('firmware version not confirmed by TDMB')
        if irq < 2 or machine.received != 2 or machine.acknowledged != 2:
            raise RuntimeError('guest did not acknowledge both mailbox replies')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('--disk','--image','--bridge','--lib'):
        p.add_argument(key,type=Path,required=True)
    p.add_argument('--ticks', type=int, default=150*32768)
    p.set_defaults(model=True, follow=True, explore=True, low=False)
    main(p.parse_args())
