"""PC-only single-flight C64x+ worker with explicit noncoherent RAM handoff.

No Unicorn calls on the worker. The generator and its ctypes mappings live on
one thread from boot to shutdown, and only a completed .803 can publish.
"""
from concurrent.futures import ThreadPoolExecutor
from ctypes import c_ubyte
from hashlib import sha256
from struct import unpack_from
from threading import Event, Lock, get_ident
from weakref import WeakKeyDictionary
from time import perf_counter_ns

from oasis_surface import ARENA, LIMIT, PIXELS


def decode_reply(before, ring):
    """Inspect the pending stock RX descriptor before touching ARM RAM."""
    base, = unpack_from('<I', before, 8)
    index, _, count = unpack_from('<3I', ring, 0x4c)
    if (count != 1 or index not in range(0x1068,0x1098,12)
            or before[8:12] != ring[8:12] or base > 0xffff0000):
        raise ValueError('invalid pending RX queue')
    tag, words, va = unpack_from('<3I', ring, index)
    if tag != 0x4803 or words < 24 or not base <= va < va+words*2 <= base+65536:
        raise ValueError('invalid decode descriptor')
    return ring[va-base:va-base+48]


class Shadow:
    def __init__(self, pa, base, image):
        self.pa, self.base, self.image = pa, base, image
        self.oasis_arena = (c_ubyte * (LIMIT-ARENA))()
        self.pool = memoryview(self.oasis_arena).cast('B')
        self.ring = None
        self.alive = None

    def mem_read(self, addr, size):
        if addr == self.base and size == len(self.image):
            return self.image
        if addr == self.pa and size == 65536:
            return self.ring
        raise ValueError('unmapped shadow read')

    def mem_write(self, addr, data):
        if addr == self.base+0x804 and len(data) == 4:
            self.alive = bytes(data)
        elif addr == self.pa and len(data) == 65536:
            self.ring = bytes(data)
        else:
            raise ValueError('unmapped shadow write')


# The PC guest owns one fixed memory arena, including when its options or
# surface object are replaced. Values cannot retain their guest through a cycle.
_arenas = WeakKeyDictionary()
_arena_lock = Lock()


class Independent:
    def __init__(self, options, cpu, execute, base, size):
        with _arena_lock:
            if cpu in _arenas:
                raise RuntimeError('DSP arena busy or quarantined')
            options.surface.check_idle()
            self.claim = object()
            _arenas[cpu] = self.claim
        # A failure at any point after the claim is fail-closed until this
        # isolated guest is disposed. Never infer ownership from a fresh INIT.
        self.owner = get_ident()
        self.cpu, self.options = cpu, options
        self.surface = options.surface
        self.queue_pa = options.pa
        image = bytes(cpu.mem_read(base, size))
        if len(image) != size:
            raise ValueError('short DSP boot image')
        self.mem = Shadow(self.queue_pa, base, image)
        self.mem.ring = self.ring()
        self.session = execute(options, self.mem)
        self.job = None
        self.in_probe = False
        self.closed = self.failed = False
        self.probe = None
        self.resume = Event()
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='oasis-dsp')
        # The generator first reads arena in next(). Publish only after the
        # factory, event and executor exist, so pre-boot allocation failures
        # cannot pin the 20 MiB shadow in long-lived guest options.
        try:
            options.arena = self.mem.oasis_arena
            self.executor.submit(next, self.session).result()
            if not self.owns_shadow() or not self.mem.pa == self.options.pa == self.queue_pa:
                raise ValueError('changed DSP boot mapping')
            if self.mem.alive is None:
                raise ValueError('no stock alive store')
            alive = self.mem.alive
            cpu.mem_write(base+0x804, alive)
            if (bytes(cpu.mem_read(base+0x804, 4)) != alive or self.mem.alive != alive
                    or not self.owns_shadow() or self.mem.pa != self.queue_pa
                    or self.options.pa != self.queue_pa):
                raise ValueError('unverified DSP alive handoff')
        except BaseException:
            self.failed = True
            self.close()
            raise

    def ring(self):
        shadow = self.mem
        if self.options.pa != self.queue_pa or shadow.pa != self.queue_pa:
            self.failed = True
            raise ValueError('changed DSP queue mapping')
        ring = bytes(self.cpu.mem_read(self.queue_pa, 65536))
        if (len(ring) != 65536 or self.mem is not shadow or shadow.pa != self.queue_pa
                or self.options.pa != self.queue_pa):
            self.failed = True
            raise ValueError('short or redirected DSP ring')
        return ring

    def owns_shadow(self):
        return (self.options.surface is self.surface and
                self.options.arena is self.mem.oasis_arena)

    def check(self):
        if (get_ident() != self.owner or self.closed or self.failed or
                not self.owns_shadow()):
            raise RuntimeError('invalid DSP session or thread')

    def _commit_ring(self, previous):
        # Do not turn a missing or partial ARM write into a mailbox reply.
        # self.failed remains set until all readback and mapping checks pass.
        shadow=self.mem
        addr,ring=shadow.pa,shadow.ring
        if len(ring)!=65536 or not self.owns_shadow() or addr!=self.options.pa:
            raise ValueError('changed DSP queue mapping')
        # A guest callback can publish a newer RX while the worker result
        # is copied. A readback only *after* writing would erase that evidence.
        if (self.ring() != previous or self.closed or not self.owns_shadow()
                or self.mem is not shadow or shadow.ring != ring):
            raise ValueError('ARM ring changed before DSP publication')
        self.cpu.mem_write(addr,ring)
        if (self.closed or self.mem is not shadow or self.ring()!=ring or
                self.closed or self.mem is not shadow or shadow.pa!=addr or
                self.options.pa!=addr or not self.owns_shadow() or shadow.ring!=ring):
            raise ValueError('unverified DSP reply ring')

    def send(self, value):
        """Only control transactions block the ARM thread."""
        self.check()
        if self.job or self.options.current_tag == 0x803:
            raise RuntimeError('command during DSP lease')
        self.failed = True
        previous = self.ring()
        self.mem.ring = previous
        result = self.executor.submit(self.session.send, value).result()
        self._commit_ring(previous)
        self.failed = False
        return result

    def _dma(self, dst, a, b):
        # Only the ARM thread may touch MICOM, USB or the guest clock.
        if self.probe is None:
            self.probe = (dst, a, b)
            if not self.resume.wait(10):
                raise RuntimeError('ARM did not service DMA probe')

    def _decode(self, value):
        spans = getattr(self.options, 'worker69_spans', None)
        if spans is not None:
            from time import monotonic_ns
            begin = monotonic_ns() - self.options.worker69_origin
        start = perf_counter_ns()
        reply = self.session.send(value)
        if spans is not None and len(spans) <= 1024:
            spans.append((begin, monotonic_ns() - self.options.worker69_origin))
        return reply, perf_counter_ns()-start

    def issue(self, value, tick, probe=None):
        self.check()
        p = self.options.surface
        if self.job or not p.active or self.options.current_tag != 0x803:
            raise RuntimeError('invalid decode submission')
        self.before = self.ring()
        # Independent decode has one credit. W1C can precede stock receive(),
        # which consumes the RX count. Never overwrite a live descriptor.
        if unpack_from('<I', self.before, 0x54)[0]:
            self.failed = True
            raise ValueError('unconsumed RX before decode')
        self.mem.ring = self.before
        self.tick = tick
        self.identity = p.owner()
        self.span = PIXELS + (64 if p.rotating else 32)
        self.original = bytes(self.cpu.mem_read(p.dest, self.span))
        if len(self.original) != self.span:
            self.failed = True
            raise ValueError('short ARM output and token snapshot')
        data = bytes(self.cpu.mem_read(p.src, p.length))
        if self.original[p.token-p.dest:p.token-p.dest+32] != p.header or sha256(data).hexdigest() != p.input_hash:
            raise ValueError('ARM mutated submission')
        src, dest = p.src-ARENA, p.dest-ARENA
        self.mem.pool[src:src+p.length] = data
        self.mem.pool[dest:dest+self.span] = self.original
        self.callback, self.probe, self.arm_window = probe, None, None
        self.resume.clear()
        self.options.split_dma_probe = bool(probe)
        self.options.dma_probe = self._dma if probe else None
        self.job = self.executor.submit(self._decode, value)

    def poll(self, check_owner=None):
        self.check()
        if self.job is None or self.in_probe:
            return None
        if self.probe and not self.resume.is_set():
            self.in_probe = True
            try:
                if self.arm_window is None:
                    barrier = self.callback(*self.probe)
                    # An ARM callback can service teardown synchronously.
                    # close() already joined the worker and cleared the lease.
                    if self.closed:
                        return None
                    self.check()
                    self.arm_window = barrier
                # A PC fault-injection barrier may hold this one partial row
                # while the owner services a virtual interrupt. Never block ARM.
                if self.arm_window is not None:
                    ready = self.arm_window()
                    if self.closed:
                        return None
                    self.check()
                    if not ready and not self.job.done():
                        return None
            except BaseException:
                self.failed = True
                self.resume.set()
                raise
            finally:
                self.in_probe = False
            self.resume.set()
        if not self.job.done():
            return None
        # The ARM probe may have dispatched a nested bus operation.
        if check_owner is not None:
            try:
                check_owner(self.cpu)
            except BaseException:
                self.failed = True
                raise
        self.failed = True
        reply, elapsed = self.job.result()
        p = self.options.surface
        if (self.identity != p.owner() or not p.active or p.worker_result is not None
                or self.options.current_tag != 0x803 or self.ring() != self.before
                or bytes(self.cpu.mem_read(p.dest, self.span)) != self.original):
            raise ValueError('ARM changed in-flight ownership or command')
        src, dest = p.src-ARENA, p.dest-ARENA
        data = self.mem.pool[src:src+p.length]
        if (sha256(data).hexdigest() != p.input_hash
                or data != self.cpu.mem_read(p.src, p.length)
                or self.mem.pool[dest+PIXELS:dest+self.span] != self.original[PIXELS:]):
            raise ValueError('stale DSP input or overwritten token')
        # Complete the output handoff before publishing the stock ring/IRQ.
        # A rejected footprint cannot receive the subsequent ARM trailer.
        payload = decode_reply(self.before, self.mem.ring)
        if p.foot.size or p.foot.bad:
            raise ValueError('unsealed or escaped DSP stores')
        # An OEM error still has to reach the waiting ARM caller. Suppress
        # output publication and let Surface.complete withhold the fence.
        packed_hash = None
        if p.valid_response(payload):
            if 0 in p.map:
                raise ValueError('incomplete DSP stores')
            # Surface.complete hashes guest bytes. Check against the actual
            # worker output first, or the previous frame can attest itself.
            addr=p.dest
            packed=bytes(self.mem.pool[dest:dest+PIXELS])
            packed_hash = sha256(packed).hexdigest()
            self.cpu.mem_write(addr,packed)
            if (self.cpu.mem_read(addr,PIXELS)!=packed or p.dest!=addr or
                    p.foot.size or p.foot.bad or not p.active):
                raise ValueError('unverified DSP output copy')
        self._commit_ring(self.before)
        if self.identity != p.owner() or not p.active or p.worker_result is not None:
            raise ValueError('changed DSP owner during publication')
        p.worker_result = (self.identity, bytes(payload), packed_hash)
        self.job = self.original = self.before = None
        self.failed = False
        return reply, self.tick, elapsed

    def close(self):
        # Only the ARM owner can retire this lease. A worker waiting for a
        # close command queued on its own executor would deadlock.
        if get_ident() != self.owner:
            raise RuntimeError('only ARM owner can close DSP session')
        if self.closed:
            return
        self.closed = True
        cpu = self.cpu
        clean = (not self.failed and self.job is None and self.owns_shadow()
                 and self.options.pa == self.mem.pa == self.queue_pa)
        self.resume.set()
        # An abandoned job must finish on its private mappings. Never copy it
        # into a restarted guest or issue an IRQ during teardown.
        try:
            self.executor.submit(self.session.close).result()
            # The close command ran behind the single outstanding job. A
            # decode fault before the next poll must not look like a clean exit.
            if self.job is not None and not self.failed:
                self.failed = True
                self.job.result()
                self.failed = False
        finally:
            self.executor.shutdown(wait=True)
            self.job = None
            # Generator finalizers run on the worker. Check again after join
            # before releasing a guest or touching a replacement binding.
            clean = clean and self.owns_shadow() and self.options.pa == self.mem.pa == self.queue_pa
            if self.options.arena is self.mem.oasis_arena:
                self.options.split_dma_probe = False
                self.options.dma_probe = None
                self.options.arena = None
            elif getattr(self.options, 'dma_probe', None) == self._dma:
                self.options.dma_probe = None
                self.options.split_dma_probe = False
            # Drop the 20 MiB shadow and captured guest references only after
            # the generator has closed and the executor join has completed.
            self.mem = self.original = self.before = self.cpu = None
            self.callback = self.arm_window = self.probe = None
        # Only a joined worker without an abandoned command and a confirmed
        # ARM return permits a new session on this guest. Exceptions above
        # leave the claim intact, even if the caller discards the options.
        if clean:
            try:
                self.surface.check_idle()
            except ValueError:
                return
            with _arena_lock:
                if _arenas.get(cpu) is not self.claim:
                    raise RuntimeError('DSP arena ownership changed')
                del _arenas[cpu]
