"""Observe .061 C64x+ MMIO in the offline engine. Never supply register values."""
from collections import Counter
from oasis_qdma24 import Audit, IPR, ICR, CACHE
from oasis_surface import START, LIMIT


class Ownership(Audit):
    def __init__(self):
        self.cfg = []
        self.serial = 0
        super().__init__()

    def start(self, cmd):
        super().start(cmd)
        self.opts = Counter()
        self.last = {}
        self.last_cache = {}
        self.traffic = Counter()

    def licfg(self, before, value, pc):
        self.cfg.append([hex(pc), hex(before), None if value is None else hex(value)])

    def descriptor(self, ch, opt, cfg, src, dst, a, b, si, di, pc):
        self.serial += 1
        tcc = (opt >> 12) & 63
        self.opts[f'{opt:#x}/{cfg:#x}'] += 1
        for name, addr, stride in (('reads',src,si),('writes',dst,di)):
            last = addr+(b-1)*stride
            if min(addr,last)<LIMIT and max(addr,last)+a>START:
                self.traffic[name+'_bounding_overlap'] += 1
                self.traffic[name+'_arena_bytes'] += sum(
                    max(0,min(LIMIT,u+a)-max(START,u)) for u in range(addr,addr+stride*b,stride)
                ) if stride else b*max(0,min(LIMIT,addr+a)-max(START,addr))
        self.last[ch] = dict(serial=self.serial, trigger_pc=hex(pc), tcc=tcc,
                             normal=not bool(opt & 2048), irq_enabled=bool(opt & (1<<20)),
                             dma_true=bool(cfg & 256), gem_true=bool(cfg & 32768))

    def transfer(self, channel, before, size):
        super().transfer(channel, before, size)
        item = self.last[channel]
        if item['tcc'] != channel:
            raise ValueError('channel/TCC mismatch outside private DMA model')
        item['coalesced'] = bool(before & (1 << channel))

    def access(self, addr, value, pending, pc):
        visible = super().access(addr, value, pending, pc)
        self.serial += 1
        if addr in CACHE:
            self.last_cache[hex(addr)] = [self.serial,hex(pc),value]
        for ch, item in self.last.items():
            if 'clear' in item:
                continue
            bit = 1 << ch
            if addr == IPR and value is None and visible & bit:
                # A pre-existing bit gives no distinct edge for the new descriptor.
                if 'read_set' not in item and not item['coalesced']:
                    item['read_set'] = self.serial
                    self.channels[ch]['distinct_reads'] += 1
            if addr == ICR and value is not None and value & pending & bit:
                item['clear'] = self.serial
                if 'read_set' not in item:
                    self.channels[ch]['clear_without_distinct_read'] += 1
        return visible

    def at_reply(self, cfg, lib, pa):
        self.logs[-1]['queue_model_pa'] = hex(pa)
        if hasattr(lib,'oasis36_snapshot'):
            import ctypes as C
            keys = ('stores pc final_addr arena_reads surface_reads mar83_reads '
                    'last_load last_load_pc queue_reads cache_ops global_wbinv '
                    'range_ops wbar words previous_mar mar_at_store '
                    'queue_mar global_polls after_global_queue after_global_mar83 '
                    'post_poll_queue post_poll_mar83 post_poll_surface '
                    'last_queue_pc last_queue_addr').split()
            row = (C.c_uint32 * (len(keys)+8))()
            lib.oasis36_snapshot.argtypes = [C.POINTER(C.c_uint32), C.c_uint32]
            lib.oasis36_snapshot.restype = C.c_uint32
            if lib.oasis36_snapshot(row, C.sizeof(row)) != C.sizeof(row):
                raise ValueError('offline observer ABI mismatch')
            self.logs[-1]['readback'] = dict(zip(keys,row[:len(keys)],strict=True))
            self.logs[-1]['readback']['regions_after_poll'] = [
                hex(i) for i in range(256) if row[len(keys)+(i>>5)] & (1<<(i&31))]
        self.logs[-1].update(licfg_changes=self.cfg[:], licfg_reply=hex(cfg),
                             opt_licfg=self.opts, last=self.last, traffic=self.traffic,
                             last_cache=self.last_cache)
        self.cfg.clear()
