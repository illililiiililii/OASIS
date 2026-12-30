"""Opt-in PC I420 device for a volatile emulator. The CE guest owns presentation."""
from hashlib import sha256
from struct import Struct, pack
from threading import get_ident
from time import perf_counter_ns

import av
import pefile
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_CPSR

from gd13my_arm import translate, abort_status
from gd13my_vid1 import NAL

INPUT, OUTPUT, ABI = 524288, 576000, 0x3253414f
JOB = Struct('<8I')
PIN = '2396be5c465b25563d5a20570911dbd1b3cdba9706bcbf6a89dde7c07b28d0b1'


UY_PIN = 'eb19fe5eb8a92d9972a7a918d6b19a9e42b29340e08194d16820dd06643e695a'
COLOR_PIN = '174fc72d5fc891e9d6a881b5b3fa3b55a2387ae8d0575a259466f82c472509ae'


class Planar:
    """One synchronous decode per AU. No resize, concealment, drops or late delivery."""
    def __init__(self):
        self.thread = get_ident()
        self.codec = av.CodecContext.create('h264', 'r')
        self.codec.thread_count = 1
        self.codec.options = {'err_detect': 'explode', 'max_pixels': '524288'}
        self.codec.open()
        if self.codec.options:
            raise ValueError('codec ignored strict options')
        self.failed = False
        self.frames = 0

    def frame(self, payload):
        if self.thread != get_ident() or self.codec is None or self.failed:
            raise RuntimeError('no decoder owner')
        self.failed = True
        if not 1 <= len(payload) <= INPUT:
            raise ValueError('invalid packet size')
        prefix = payload.find(b'\x00\x00\x01',0,64)
        if prefix < 0 or any(payload[:prefix]):
            raise ValueError('Annex B input required')
        slices = [(header[0]&31, data[0]) for header,data in NAL.findall(payload) if 1 <= header[0]&31 <= 5]
        if (not slices or not slices[0][1]&128 or sum(bool(value&128) for _,value in slices) != 1
                or any(kind not in (1,5) for kind,_ in slices)):
            raise ValueError('one complete picture required')
        frame, = self.codec.decode(av.Packet(payload))
        if (frame.is_corrupt or frame.format.name != 'yuv420p'
                or (frame.width, frame.height) != (800,480) or len(frame.planes) != 3):
            raise ValueError('invalid picture')
        if not self.frames and not frame.key_frame:
            raise ValueError('missing initial keyframe')
        result = self._pack(frame)
        self.frames += 1
        self.failed = False
        return result

    @staticmethod
    def _planes(frame):
        if len(frame.planes) != 3:
            raise ValueError('plane count')
        for plane, (w,h) in zip(frame.planes, ((800,480),(400,240),(400,240)), strict=True):
            pitch = plane.line_size
            if (plane.width,plane.height) != (w,h) or not w <= pitch <= 4096:
                raise ValueError('plane geometry')
            source = memoryview(plane)
            if (source.ndim != 1 or source.itemsize != 1 or not source.c_contiguous
                    or len(source) < pitch*h):
                raise ValueError('short plane')
            yield source,w,h,pitch

    def _pack(self,frame):
        result = bytearray(OUTPUT)
        offset = 0
        for source,w,h,pitch in self._planes(frame):
            dst = memoryview(result)[offset:offset+w*h]
            if pitch == w:
                dst[:] = source[:w*h]
            else:
                for y in range(h):
                    dst[y*w:(y+1)*w] = source[y*pitch:y*pitch+w]
            offset += w*h
        return bytes(result)

    def discard(self):
        """Release a failed or cancelled decoder without flushing delayed output."""
        if self.thread != get_ident():
            raise RuntimeError('no decoder owner')
        self.failed = True
        self.codec = None

    def close(self):
        if self.thread != get_ident() or self.codec is None:
            raise RuntimeError('no decoder owner')
        codec, self.codec = self.codec, None
        if self.failed or codec.decode(None):
            raise ValueError('unconsumed video')


def ranges(guest, va, size, write=False, *, pages=None, group=False):
    """Map each live page on the stopped ARM thread, then coalesce adjacent RAM."""
    if va < 4096 or not 0 < size <= INPUT + OUTPUT or va+size > 1 << 32:
        raise ValueError('guest range')
    cpu = guest.cpu
    cpsr = cpu.reg_read(UC_ARM_REG_CPSR)
    if group and pages is not None:
        raise ValueError('conflicting page readers')
    if group and size>32768:
        from range96_pc import RangeRegisters
        view=RangeRegisters(cpu)
        try:
            return _pages(guest,view,cpsr,va,size,write,None)
        finally:
            view.finish(cpsr)
    return _pages(guest,cpu,cpsr,va,size,write,pages)


def _pages(guest,cpu,cpsr,va,size,write,pages):
    result = []
    while size:
        length = min(4096-(va & 4095), size)
        loc = translate(cpu, va) if pages is None else pages.resolve(cpu,va)
        if (not loc or loc.physical is None or not guest.contains_ram(loc.physical,length)
                or abort_status(cpu, loc, cpsr, write=write, fetch=False)):
            raise ValueError('inaccessible guest page')
        if write:
            access = (((loc.l2 >> 4) & 3 | (loc.l2 >> 7) & 4) if loc.l2 is not None
                      else ((loc.l1 >> 10) & 3 | (loc.l1 >> 13) & 4))
            if access == 0 or access & 4:
                raise ValueError('read-only page')
        if result and result[-1][0]+result[-1][1] == loc.physical:
            result[-1][1] += length
        else:
            result.append([loc.physical,length])
        va += length
        size -= length
    return result


def section(buffers, start, length):
    """Slice only a mapping verified for this call, including across nonadjacent pages."""
    if start < 0 or length < 1:
        raise ValueError('invalid section')
    for pa,n in buffers:
        if start >= n:
            start -= n
            continue
        used = min(n-start,length)
        yield pa+start,used
        start = 0
        length -= used
        if not length:
            return
    raise ValueError('short mapping')


def disjoint(*buffers):
    spans = sorted((p,p+n) for buf in buffers for p,n in buf)
    if any(a[1] > b[0] for a,b in zip(spans,spans[1:])):
        raise ValueError('overlapping RAM')


class VideoDevice:
    def __init__(self, guest, fixture, *, desktop=False, color=False, native=False, packed=False,
                 direct_desktop=False, page_trial=False, plane_trial=False, pack_trial=False, group_trial=False):
        # The desktop opts in to just the synchronous pinned UYVY producer.
        # The BGRA experiment and the offline digest path remain separate.
        if (not __debug__ or (color and desktop and not direct_desktop) or
                (direct_desktop and not (desktop and packed and color and not native)) or
                (native and not color) or
                (packed and (not color or native)) or
                sha256(fixture.data).hexdigest() != (UY_PIN if packed else COLOR_PIN if color else PIN) or
                (fixture.anchor,fixture.service,fixture.mailbox,fixture.color) !=
                (4232,4096,12304,12336 if color else 0)):
            raise ValueError('unreviewed video fixture')
        if group_trial and (not pack_trial or (desktop and not direct_desktop)):
            raise ValueError('explicit packed video required')
        self.group_trial=group_trial
        if pack_trial and not plane_trial:
            raise ValueError('separate packed PC planes required')
        if plane_trial and (not packed or page_trial):
            raise ValueError('isolated packed transfer required')
        self.plane_trial = plane_trial
        self.pages = None
        if page_trial:
            if desktop or not packed:
                raise ValueError('isolated packed test only')
            from page92_pc import Pages
            self.pages = Pages(guest.cpu)
        self.packed = packed
        self.convert = None
        if color:
            if packed:
                from pc92_color import uyvy, uyvy_desktop
                if pack_trial:
                    from pack96_pc import packer
                    self.convert=packer()
                else:
                    self.convert = uyvy_desktop if desktop else uyvy
            elif native:
                from color92_pc import native as compiled
                self.convert = compiled()
            else:
                from pc92_color import convert
                self.convert = convert
            self.backend = 'UYVY' if packed else 'SSE2' if native else 'numpy'
            self.colors = self.color_miss = self.color_ns = 0
            self.color_hash = None if desktop else sha256()
            self.last_color = 0
        self.guest = guest
        self.fixture = fixture
        self.thread = get_ident()
        self.base = self.hook = self.owner = self.codec = None
        self.decoded = self.opens = self.closes = self.decode_ns = self.total_ns = 0
        self.digest = None if desktop else sha256()
        self.rejected = 0
        self.disposed = False

    def mapping(self,va,size,write=False):
        if self.group_trial and (self.disposed or self.thread!=get_ident()):
            raise RuntimeError('inactive PC video mapping')
        return ranges(self.guest,va,size,write,pages=self.pages,group=self.group_trial)

    def bind(self, cpu, lr):
        if self.disposed or cpu is not self.guest.cpu or self.thread != get_ident():
            raise RuntimeError('wrong ARM owner')
        base = lr-self.fixture.anchor
        if base < 0 or base & 4095:
            return
        # Only a real call from the pinned test DLL can register a mailbox.
        # Neither the guest clock nor any of the driver's code is changed.
        entry = base+self.fixture.service
        with pefile.PE(data=self.fixture.data) as pe:
            code = pe.get_memory_mapped_image(ImageBase=base)[4096:4096+(1052 if self.packed else 924 if self.convert else 772)]
        try:
            page = self.mapping(entry, len(code))
        except ValueError:
            return  # unrelated caller, no registration
        if len(page) != 1 or cpu.mem_read(*page[0]) != code:
            return
        if self.hook is not None:
            if self.base != base or self.owner is not None:
                raise RuntimeError('replaced video owner')
            return
        self.base = base
        self.code = code
        self.hook = cpu.hook_add(UC_HOOK_CODE,self.service,begin=entry,end=entry)
        cpu.ctl_remove_cache(entry,entry+8)

    def service(self, cpu, address, size, _):
        start = perf_counter_ns()
        if (self.disposed or self.thread != get_ident() or self.guest.cpu is not cpu or size != 4
                or address != self.base+self.fixture.service):
            raise RuntimeError('wrong video callback')
        msg = cpu.reg_read(UC_ARM_REG_R0)
        if self.convert and msg == self.base+self.fixture.color:
            self.paint(cpu,address,msg)
            self.color_ns += perf_counter_ns()-start
            return
        if msg != self.base+self.fixture.mailbox:
            return  # another address space
        code = self.mapping(address,len(self.code))
        if len(code) != 1 or cpu.mem_read(*code[0]) != self.code:
            raise ValueError('replaced fixture')
        box, = self.mapping(msg,JOB.size,True)
        abi, op, seq, ptr, length, dest, capacity, result = JOB.unpack(cpu.mem_read(*box))
        if (abi != ABI or capacity != OUTPUT or ptr+INPUT != dest or result
                or length > INPUT or bool(length) != (op == 2)):
            raise ValueError('invalid video request')
        if op == 1:
            if self.owner is not None or seq:
                raise ValueError('overlapping session')
            buffers = self.mapping(ptr, INPUT+OUTPUT, True)
            disjoint(code, [box], buffers)
            # Publish the lease only after the decoder has really opened.
            if self.plane_trial:
                from planes96 import Planes
                decoder = Planes()
            else:
                decoder = Planar()
            self.owner = (ptr, box, buffers)
            self.codec = decoder
            if self.packed:
                self.last_color = 0
            self.opens += 1
        elif not self.owner or self.owner[:2] != (ptr,box):
            raise ValueError('unknown lease')
        elif op == 2 and seq == self.codec.frames + 1:
            current = self.mapping(ptr,INPUT+OUTPUT,True)
            if current != self.owner[2]:
                raise ValueError('changed buffer lease')
            data = list(section(current,0,length))
            out = list(section(current,INPUT,OUTPUT))
            disjoint(code, [box], data, out)
            payload = b''.join(cpu.mem_read(p,n) for p,n in data)
            before = perf_counter_ns()
            try:
                pixels = self.codec.frame(payload)
            except (ValueError,av.FFmpegError):
                # Do not publish or acknowledge. The FF10 owner decides
                # whether to restart from its original first AU or stop.
                self.rejected += 1
                return
            self.decode_ns += perf_counter_ns()-before
            offset = 0
            for physical,n in out:
                cpu.mem_write(physical,pixels[offset:offset+n])
                offset += n
            if offset != OUTPUT:
                raise ValueError('incomplete device write')
            if self.digest is not None:
                self.digest.update(pixels)
            self.decoded += 1
        elif op == 3 and seq == self.codec.frames + int(self.codec.failed):
            if self.codec.failed:
                self.codec.discard()
            else:
                self.codec.close()
            self.owner = self.codec = None
            self.closes += 1
        else:
            raise ValueError('video request out of order')
        cpu.mem_write(box[0]+28,pack('<I',ABI))
        self.total_ns += perf_counter_ns()-start

    def paint(self,cpu,address,msg):
        """A synchronous painting request uses its own box, after decoder open."""
        if self.owner is None or not self.codec or self.thread != get_ident():
            raise ValueError('no active session')
        code = self.mapping(address,len(self.code))
        if len(code)!=1 or cpu.mem_read(*code[0])!=self.code:
            raise ValueError('replaced color fixture')
        box, = self.mapping(msg,JOB.size,True)
        abi,op,seq,src,length,dst,size,result = JOB.unpack(cpu.mem_read(*box))
        expected = (ABI,5,self.codec.frames,OUTPUT,768000,0) if self.packed else (ABI,4,0,OUTPUT,1536000,0)
        if ((abi,op,seq,length,size,result)!=expected or
                (src|dst)&3 or not src or not dst or dst+size>1<<32):
            raise ValueError('invalid color request')
        ptr,decoder_box,lease = self.owner
        if self.packed and (src!=ptr+INPUT or not seq or seq<=self.last_color or self.codec.failed or
                            self.colors+self.color_miss>=self.decoded):
            raise ValueError('no fresh I420 picture')
        if (self.mapping(ptr, INPUT+OUTPUT,True)!=lease or
                self.mapping(self.base+self.fixture.mailbox,JOB.size,True)!=[decoder_box] or
                decoder_box[0]+JOB.size!=box[0]):
            raise ValueError('changed color lease')
        # A decoded picture can be skipped by stock preemption. Counting
        # previous conversions alone would permit a later duplicate.
        if self.packed:
            self.last_color = seq
        # A worker's new destination may need a genuine CE demand fault.
        # Return 0 without any writes; the ARM painter will handle the fault.
        try:
            data = list(section(lease,INPUT,length)) if self.packed else self.mapping(src,length)
            target = (self.mapping(dst,size//2,True)+
                      self.mapping(dst+size//2,size//2,True))
        except ValueError:
            self.color_miss += 1
            return
        disjoint(code,[box,decoder_box],lease,[] if self.packed else data,target)
        pixels = self.convert(b''.join(cpu.mem_read(p,n) for p,n in data))
        if len(pixels)!=size or sum(n for _,n in target)!=size:
            raise ValueError('invalid color extent')
        offset=0
        for p,n in target:
            cpu.mem_write(p,pixels[offset:offset+n])
            offset += n
        if self.color_hash is not None:
            self.color_hash.update(pixels)
        self.colors += 1
        cpu.mem_write(box[0]+28,pack('<I',ABI))

    def dispose(self):
        # A decoder close allows a new session. Destruction of this ARM
        # device is terminal, including when the host unwinds an exception.
        if self.thread != get_ident():
            raise RuntimeError('wrong ARM owner')
        self.disposed = True
        try:
            if self.hook is not None:
                self.guest.cpu.hook_del(self.hook)
                self.hook = None
        finally:
            if self.codec is not None:
                self.codec.discard()
            self.owner = self.codec = None

    def finish(self):
        dirty = self.owner is not None or self.codec is not None
        self.dispose()
        if (dirty or self.rejected or self.digest is None or not self.opens
                or self.opens != self.closes or not self.decoded):
            raise ValueError('incomplete video lifecycle')
        color = {}
        if self.convert:
            if not self.colors or self.colors+self.color_miss!=self.decoded:
                raise ValueError('incomplete color coverage',self.decoded,self.colors,self.color_miss)
            color = dict(backend=self.backend,converted=self.colors,arm_fallback=self.color_miss,
                         color_ms=round(self.color_ns/1e6,3))
            color['uyvy' if self.packed else 'bgra']=self.color_hash.hexdigest()
        return dict(**color, frames=self.decoded, sessions=self.closes, i420=self.digest.hexdigest(),
                    decode_ms=round(self.decode_ns/1e6,3), service_ms=round(self.total_ns/1e6,3))


def install(fixture,image,parts,sectors,*,color=False,packed=False):
    """Replace the codec only inside the standalone test's in-memory COW chain."""
    from check89_live import mount, v
    from oasis88_package import DYNAMIC

    if not isinstance(image, v.AppPartitionOverlay) or type(sectors) is not dict:
        raise ValueError('virtual CE overlay required')
    if (not __debug__ or (packed and not color) or
            sha256(fixture.data).hexdigest() != (UY_PIN if packed else COLOR_PIN if color else PIN)):
        raise ValueError('fixture digest')
    path = '/Application/NAVI/i30sf9.dll'
    expected, = (v for p,v in DYNAMIC.items() if p.name == 'i30sf9.dll')
    with mount(image,parts,sectors,0,True) as fs:
        reference = fs.readbytes(path)
        assert sha256(reference).hexdigest() == expected
        assert len(reference) >= len(fixture.data)
        payload = fixture.data.ljust(len(reference), b'\0')
        with fs.openbin(path,'r+') as stream:
            assert stream.write(payload) == len(reference)
    with mount(image,parts,sectors,0) as fs:
        assert fs.readbytes(path) == payload
