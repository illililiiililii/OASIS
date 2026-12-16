"""PC-only single-flight C64x+ worker with explicit noncoherent RAM handoff.

No Unicorn calls on the worker. The generator and its ctypes mappings live on
one thread from boot to shutdown, and only a completed .803 can publish.
"""
from concurrent.futures import ThreadPoolExecutor
from ctypes import c_ubyte
from hashlib import sha256
from threading import Event, get_ident
from time import perf_counter_ns

from oasis_surface import ARENA, LIMIT, PIXELS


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


class Independent:
    def __init__(self, options, cpu, execute, base, size):
        self.owner = get_ident()
        self.cpu, self.options = cpu, options
        self.mem = Shadow(options.pa, base, bytes(cpu.mem_read(base, size)))
        self.mem.ring = self.ring()
        options.arena = self.mem.oasis_arena
        self.session = execute(options, self.mem)
        self.job = None
        self.closed = self.failed = False
        self.probe = None
        self.resume = Event()
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='oasis-dsp')
        try:
            self.executor.submit(next, self.session).result()
            if self.mem.alive is None:
                raise ValueError('no stock alive store')
            cpu.mem_write(base+0x804, self.mem.alive)
        except BaseException:
            self.close()
            raise

    def ring(self):
        return bytes(self.cpu.mem_read(self.options.pa, 65536))

    def check(self):
        if get_ident() != self.owner or self.closed or self.failed:
            raise RuntimeError('invalid DSP session or thread')

    def send(self, value):
        """Only control transactions block the ARM thread."""
        self.check()
        if self.job or self.options.current_tag == 0x803:
            raise RuntimeError('command during DSP lease')
        self.mem.ring = self.ring()
        self.failed = True
        result = self.executor.submit(self.session.send, value).result()
        self.cpu.mem_write(self.options.pa, self.mem.ring)
        self.failed = False
        return result

    def _dma(self, dst, a, b):
        # Only the ARM thread may touch MICOM, USB or the guest clock.
        if self.probe is None:
            self.probe = (dst, a, b)
            if not self.resume.wait(10):
                raise RuntimeError('ARM did not service DMA probe')

    def _decode(self, value):
        start = perf_counter_ns()
        reply = self.session.send(value)
        return reply, perf_counter_ns()-start

    def issue(self, value, tick, probe=None):
        self.check()
        p = self.options.surface
        if self.job or not p.active or self.options.current_tag != 0x803:
            raise RuntimeError('invalid decode submission')
        self.before = self.ring()
        self.mem.ring = self.before
        self.tick = tick
        self.identity = p.seq, p.src, p.dest, p.length, p.header, p.input_hash
        self.original = bytes(self.cpu.mem_read(p.dest, PIXELS+32))
        data = bytes(self.cpu.mem_read(p.src, p.length))
        if self.original[PIXELS:] != p.header or sha256(data).hexdigest() != p.input_hash:
            raise ValueError('ARM mutated submission')
        src, dest = p.src-ARENA, p.dest-ARENA
        self.mem.pool[src:src+p.length] = data
        self.mem.pool[dest:dest+PIXELS+32] = self.original
        self.callback, self.probe = probe, None
        self.resume.clear()
        self.options.split_dma_probe = bool(probe)
        self.options.dma_probe = self._dma if probe else None
        self.job = self.executor.submit(self._decode, value)

    def poll(self):
        self.check()
        if self.job is None:
            return None
        if self.probe and not self.resume.is_set():
            try:
                self.callback(*self.probe)
            except BaseException:
                self.failed = True
                raise
            finally:
                self.resume.set()
        if not self.job.done():
            return None
        self.failed = True
        reply, elapsed = self.job.result()
        p = self.options.surface
        if (self.identity != (p.seq, p.src, p.dest, p.length, p.header, p.input_hash) or not p.active
                or self.options.current_tag != 0x803 or self.ring() != self.before
                or bytes(self.cpu.mem_read(p.dest, PIXELS+32)) != self.original):
            raise ValueError('ARM changed in-flight ownership or command')
        src, dest = p.src-ARENA, p.dest-ARENA
        data = self.mem.pool[src:src+p.length]
        if (sha256(data).hexdigest() != p.input_hash
                or data != self.cpu.mem_read(p.src, p.length)
                or self.mem.pool[dest+PIXELS:dest+PIXELS+32] != p.header):
            raise ValueError('stale DSP input or overwritten token')
        # Complete the output handoff before publishing the stock ring/IRQ.
        # A rejected footprint cannot receive the subsequent ARM trailer.
        if p.foot.size or p.foot.bad or 0 in p.map:
            raise ValueError('incomplete or escaped DSP stores')
        self.cpu.mem_write(p.dest, bytes(self.mem.pool[dest:dest+PIXELS]))
        self.cpu.mem_write(self.options.pa, self.mem.ring)
        self.job = self.original = self.before = None
        self.failed = False
        return reply, self.tick, elapsed

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.resume.set()
        # An abandoned job must finish on its private mappings. Never copy it
        # into a restarted guest or issue an IRQ during teardown.
        try:
            self.executor.submit(self.session.close).result()
        finally:
            self.executor.shutdown(wait=True)
            self.job = None
            self.options.split_dma_probe = False
            self.options.dma_probe = None
            self.options.arena = None
