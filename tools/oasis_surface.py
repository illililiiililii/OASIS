"""Only the PC interpreter can attest committed surface stores. No device ABI."""
import ctypes as C
from hashlib import sha256
from struct import pack, unpack

ARENA, START, LIMIT = 0x82800000, 0x83600000, 0x83c00000
CAPACITY, PIXELS = 300*1024, 800*480*2
ROTATING = 0x244c5345
REQUEST, DONE = 0x234c5345, 0x23444f4e
BLACK = bytes((128,16))*384000
U = C.c_uint32


class Footprint(C.Structure):
    _fields_ = [(name, U) for name in ('dest','size','bad','first_pc','last_pc','stores')] + [
        ('written', C.c_void_p)]


class Surface:
    """Single DSP writer per lease. Only .061 800x480 UYVY, contiguous."""
    def __init__(self):
        self.map = bytearray(PIXELS)
        self.foot = Footprint(0, PIXELS, 0, 0, 0, 0, C.addressof(U.from_buffer(self.map)))
        self.active = False
        self.acquiring = False
        self.seq = 0
        self.generation = 0
        self.pending = None
        self.worker_result = None
        self.published = None
        self.published_owner = None
        self.returning = False
        self.retired = 0
        self.quarantined = False

    def restart(self):
        self.check_idle()
        self.seq = 0
        self.generation += 1

    def check_idle(self):
        """Inspect the last lease too, even if there is no next submit."""
        if self.foot.bad:
            raise ValueError('late DSP store in shared arena')
        if self.quarantined:
            raise ValueError('quarantined DSP output')
        if (self.acquiring or self.active or self.pending is not None or self.published is not None
                or self.published_owner is not None or self.worker_result is not None):
            raise ValueError('outstanding output lease')

    def owner(self):
        return (self.generation, self.seq, self.src, self.dest, self.length, self.token,
                self.header, self.rotating, self.input_hash)

    def check_return(self, cpu, verify_owner=None):
        if (self.published is None)!=(self.published_owner is None):
            raise ValueError('incomplete publication record')
        if self.published is not None:
            # A store can arrive after the C64x+ reply and IRQ acknowledgement.
            # Never count an empty token as retirement in that case.
            if self.foot.bad or self.foot.size:
                raise ValueError('unsealed or late DSP store during return')
            if self.returning:
                raise ValueError('reentrant DSP output return')
            token = self.published
            owner = self.published_owner
            if self.owner()!=owner or self.token!=token:
                raise ValueError('owner changed before return')
            self.returning = True
            try:
                cleared = bytes(cpu.mem_read(token, 32))
                if verify_owner is not None:
                    verify_owner()
            finally:
                self.returning = False
            if cleared != bytes(32):
                raise ValueError('shared output still owned by ARM')
            if (self.foot.bad or self.foot.size or self.published!=token
                    or self.owner()!=owner or self.published_owner!=owner):
                raise ValueError('late DSP store or owner changed during return')
            self.published = None
            self.published_owner = None
            self.retired += 1

    def submit(self, cpu, payload):
        if len(payload) != 64 or self.pending is not None or self.active or self.published is not None:
            raise ValueError('invalid or overlapping decode')
        self.check_idle()
        command = bytes(payload)
        tag, dest, _, src, length = unpack('<5I', command[:20])
        if (tag & 65535 != 0x803 or not 0 < length <= CAPACITY or
                not START <= dest <= LIMIT-PIXELS-4096 or not START <= src <= LIMIT-CAPACITY or
                (dest | src) & 3 or not (src+CAPACITY <= dest or dest+PIXELS+4096 <= src) or
                int.from_bytes(command[44:48], 'little') != 1600):
            raise ValueError('unsupported VID layout')
        if self.seq and (src,dest) != (self.src,self.dest):
            raise ValueError('redirected DMA')
        # Reading the guest header and input can dispatch other callbacks. Do
        # not expose an idle pool or commit partial lease state during a read.
        previous = self.owner() if self.seq else (self.generation,0)
        seq = self.seq+1
        token = dest+PIXELS
        peer = token+32*(seq & 1)
        self.acquiring = True
        try:
            if seq==1:
                magic = bytes(cpu.mem_read(token,4))
                if len(magic)!=4:
                    raise ValueError('short lease prefix')
                rotating = int.from_bytes(magic,'little') == ROTATING
            else:
                rotating = self.rotating
            if rotating:
                if bytes(cpu.mem_read(peer,32)) != bytes(32):
                    raise ValueError('previous token not clear')
                token += 32*((seq-1) & 1)
            header = bytes(cpu.mem_read(token,32))
            if header != pack('<8I', ROTATING if rotating else REQUEST, seq, src, length, 0,0,0,0):
                raise ValueError('missing or stale PC lease')
            source = cpu.mem_read(src,length)
            if len(source)!=length:
                raise ValueError('incomplete DSP input')
            fingerprint = sha256(source).hexdigest()
            if ((rotating and bytes(cpu.mem_read(peer,32))!=bytes(32))
                    or bytes(cpu.mem_read(token,32))!=header or bytes(payload)!=command or self.seq+1!=seq
                    or previous!=(self.owner() if self.seq else (self.generation,0))):
                raise ValueError('input lease changed during acquisition')
        finally:
            self.acquiring = False
        self.begin(dest)
        self.rotating = rotating
        self.src, self.dest, self.seq = src, dest, seq
        self.token = token
        self.length, self.header = length, header
        self.input_hash = fingerprint

    def begin(self, dest):
        self.check_idle()
        self.foot.size = PIXELS
        self.map[:] = bytes(PIXELS)
        self.foot.dest = dest
        self.foot.stores = self.foot.first_pc = self.foot.last_pc = self.foot.bad = 0
        self.dma_bytes = 0
        self.active = True

    def install(self, lib, cpu, callback_type):
        fn = C.cast(lib.c6x_surface_write, callback_type)
        lib.watch_writes(cpu, START, LIMIT-1, fn, C.byref(self.foot))

    def seal(self):
        # Any later DSP store in the shared arena invalidates the lease.
        self.foot.size = 0

    def check_dma_rows(self, dst, width, count, stride):
        """Validate the entire signed-stride descriptor before copying row 0."""
        if width <= 0 or count <= 0:
            raise ValueError('empty DMA')
        last = dst + (count - 1) * stride
        lo, hi = min(dst, last), max(dst, last) + width
        if lo < 0 or hi > 1 << 32:
            raise ValueError('DMA address wrap')
        if hi <= START or lo >= LIMIT:
            return  # other mapped pools remain subject to region() checks
        if not self.active or lo < self.foot.dest or hi > self.foot.dest + self.foot.size:
            raise ValueError('DMA rectangle outside output')

    def dma(self, dst, size):
        # A slice must never resize the bitmap exported to the store observer.
        self.check_dma_rows(dst, size, 1, 0)
        if dst+size <= START or dst >= LIMIT:
            return
        off = dst-self.foot.dest
        self.map[off:off+size] = b'\x01'*size
        self.dma_bytes += size

    def finish(self):
        self.active = False
        f = self.foot
        return dict(stores=f.stores, first_pc=hex(f.first_pc), last_pc=hex(f.last_pc),
                    dma_bytes=self.dma_bytes, outside=bool(f.bad), missing=self.map.count(0))

    def valid_response(self, response):
        return (len(response) >= 48 and response[:2] == b'\x03\x48'
                and not int.from_bytes(response[4:6], 'little')
                and int.from_bytes(response[24:28], 'little') == self.length
                and unpack('<HH', response[10:14]) == (800,480))

    def lease_intact(self, cpu):
        if bytes(cpu.mem_read(self.token, 32)) != self.header:
            return False
        # A second owner cannot submit until the current IRQ has been
        # retired. After publication the peer slot may legitimately change.
        if self.rotating:
            peer = self.dest + PIXELS + 32*(self.seq & 1)
            if bytes(cpu.mem_read(peer, 32)) != bytes(32):
                return False
        return True

    def complete(self, cpu, response, drop=False):
        if not self.active or len(response) < 48:
            raise ValueError('no outstanding surface or short response')
        # finish() clears active and IRQ consumes pending. A read fault or
        # rejected response between these stages must not make the pool idle.
        self.quarantined = True
        coverage = self.finish()
        data = bytes(cpu.mem_read(self.dest, PIXELS))
        digest = sha256(data).hexdigest()
        # The async worker already retired. Do not let a later ARM write or
        # changed RX (including OEM error -> success) become the reference.
        if self.worker_result is not None:
            owner, payload, packed_hash = self.worker_result
            if (self.owner() != owner or response[:48] != payload
                    or (packed_hash is not None and packed_hash != digest)):
                raise ValueError('changed DSP worker result at ARM delivery')
            self.worker_result = None
        consumed = int.from_bytes(response[24:28], 'little')
        status = int.from_bytes(response[4:6], 'little')
        valid = (not self.foot.size and self.valid_response(response)
                 and not coverage['outside'] and not coverage['missing'] and
                 self.lease_intact(cpu) and
                 sha256(cpu.mem_read(self.src,self.length)).hexdigest() == self.input_hash)
        item = dict(generation=self.generation, seq=self.seq, output_pa=self.dest, input_pa=self.src, size=self.length,
                    consumed=consumed, status=status, black=data == BLACK, fenced=False,
                    input_sha256=self.input_hash, packed_sha256=digest, **coverage)
        # The caller enriches its log between reply and IRQ. Keep an independent
        # snapshot of all evidence used for publication.
        self.pending = (item, item.copy(), valid and not drop and len(data)==PIXELS,
                        self.token, self.header, self.rotating)
        return item

    def acknowledge(self, cpu, verify_owner=None):
        if self.pending is None:
            raise ValueError('unexpected IRQ acknowledgment')
        item, evidence, valid, address, header, rotating = self.pending
        self.pending = None
        owner = (evidence['generation'], evidence['seq'], evidence['input_pa'],
                 evidence['output_pa'], evidence['size'], address, header, rotating, evidence['input_sha256'])

        def same_owner():
            return self.owner() == owner

        # The guest can run after complete() and before the IRQ clear. A
        # matching trailer alone cannot attest the bytes ARM will consume.
        if (valid and all(item.get(k)==v for k,v in evidence.items()) and not self.foot.bad and not self.foot.size
                and same_owner()
                and self.lease_intact(cpu)
                and sha256(cpu.mem_read(evidence['input_pa'], evidence['size'])).hexdigest() == evidence['input_sha256']
                and sha256(cpu.mem_read(evidence['output_pa'], PIXELS)).hexdigest() == evidence['packed_sha256']
                # Reads of guest RAM can dispatch a callback. Recheck the lease
                # at the publication boundary before writing either trailer.
                and same_owner() and self.lease_intact(cpu) and same_owner()
                and not self.foot.bad and not self.foot.size
                and all(item.get(k)==v for k,v in evidence.items())):
            # A normal black second IDR is possible during AA startup.
            # The .061 startup clear adds 192000 stores ending at 83f08f78.
            black_retry = (self.seq == 2 and item['black'] and item['stores'] == PIXELS//4
                           and item['first_pc'] == '0x83d94c18' and item['last_pc'] == '0x83d94fbc'
                           and not item['dma_bytes'])
            code = 0x23424c4b if black_retry else DONE
            item['normal_black_retry'] = black_retry
            tail = pack('<4I',code,self.seq,self.dest,self.length)
            if verify_owner is not None:
                verify_owner()
            cpu.mem_write(address+16, tail)
            if (bytes(cpu.mem_read(address,32)) != header[:16]+tail
                    or self.foot.bad or self.foot.size or not same_owner()):
                raise ValueError('unverified PC completion write')
            if verify_owner is not None:
                verify_owner()
            self.published = address
            self.published_owner = owner
            item['fenced'] = True
            self.quarantined = False
