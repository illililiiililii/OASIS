"""Authenticated ARM AA session with an ELF or relocated PE codec and optional ARM overlay provider."""
import argparse
import json
import ssl
import struct
from hashlib import sha256
from pathlib import Path
from time import process_time_ns, perf_counter_ns

import av
from elftools.elf.elffile import ELFFile
from unicorn.arm_const import UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC
from measure_ce_pipeline import Bench, ce, test_identity
from verify_ce_vid1_matrix import decoder, planar_bytes

API = 0x02f00000
PIN = '75dbf26302facc6e41d2f2d687ea26009e37048f5992fae719742b82ae12207a'


def load_arm(cpu, path):
    assert sha256(path.read_bytes()).hexdigest() == PIN
    cpu.mem_map(0x1000, 0x2800000-0x1000)
    cpu.mem_map(API, 4096)
    cpu.reg_write(UC_ARM_REG_C1_C0_2, 0xf00000)
    cpu.reg_write(UC_ARM_REG_FPEXC, 1 << 30)
    with path.open('rb') as f:
        image = ELFFile(f)
        for seg in image.iter_segments():
            if seg['p_type'] == 'PT_LOAD':
                assert 4096 <= seg['p_vaddr'] < seg['p_vaddr'] + seg['p_memsz'] < 0x800000
                cpu.mem_write(seg['p_vaddr'], seg.data())
        syms = image.get_section_by_name('.symtab')
        names = ['decoder_open','decoder_step','decoder_pack','heap_used','decoder_close']
        cpu.mem_write(API, struct.pack('<6I', 0x46465438, *(syms.get_symbol_by_name(n)[0]['st_value'] for n in names)))


def load_pe(guest, path, base):
    import pefile
    from build_ce_ffmpeg_pe import API as imports, NAMES
    cpu = guest.cpu
    pe = pefile.PE(data=path.read_bytes())
    assert pe.FILE_HEADER.Machine == 0x1c2 and pe.OPTIONAL_HEADER.Subsystem == 9
    cpu.mem_map(API, 4096)
    cpu.reg_write(UC_ARM_REG_C1_C0_2, 0xf00000)
    cpu.reg_write(UC_ARM_REG_FPEXC, 1 << 30)
    from unicorn import UC_HOOK_MEM_INVALID
    from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_LR
    def fault(cpu, access, address, size, value, data):
        print('memory fault',hex(address),hex(cpu.reg_read(UC_ARM_REG_PC)),hex(cpu.reg_read(UC_ARM_REG_LR)))
        return False
    cpu.hook_add(UC_HOOK_MEM_INVALID,fault)
    image = pe.get_memory_mapped_image(ImageBase=base)
    cpu.mem_map(base, pe.OPTIONAL_HEADER.SizeOfImage)
    cpu.mem_write(base, bytes(image))
    rom = json.loads(ce.FORMAT.read_bytes())['modules']['coredll.dll']['exports']
    names = {e['ordinal']:e['name'] for e in rom}
    table, = pe.DIRECTORY_ENTRY_IMPORT
    assert [names[e.ordinal] for e in table.imports] == list(imports)
    for e in table.imports:
        guest.put(base+e.address-pe.OPTIONAL_HEADER.ImageBase, guest.hook(names[e.ordinal]))
    exports = {s.name.decode():base+s.address for s in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    assert sorted(exports) == sorted(NAMES)
    cpu.mem_write(API,struct.pack('<6I',0x46465438,*(exports[k] for k in NAMES)))
    from unicorn import UC_HOOK_CODE
    for name in ('decoder_step','decoder_pack'):
        addr = exports[name]
        cpu.hook_add(UC_HOOK_CODE, guest.enter, name, begin=addr, end=addr)
    def entry(reason):
        guest.run(base+pe.OPTIONAL_HEADER.AddressOfEntryPoint-guest.base,(base,reason,0))
    entry(1)
    return entry


class Overlay:
    def __init__(self, path, build):
        import pefile
        from verify_ce_ddraw_output import DirectDraw, GEOMETRY
        assert sha256(path.read_bytes()).hexdigest() == '321c530d53635c46fd2e9d4518835e45615aae0e417f361810eaaec366cd8513'
        nav = (build/'i30nav.dll').read_bytes()
        self.abi = json.loads((build/'abi.json').read_bytes())['i30nav.dll']
        assert sha256(nav).hexdigest() == self.abi['sha256']
        t = self.t = DirectDraw(path)
        t.instruction_limit = 0
        t.timeout_us = 10000000
        image = pefile.PE(data=nav).get_memory_mapped_image(ImageBase=0x30000000)
        t.cpu.mem_map(0x30000000,(len(image)+4095)&~4095)
        t.cpu.mem_write(0x30000000,bytes(image))
        t.cpu.reg_write(UC_ARM_REG_C1_C0_2,0xf00000)
        t.cpu.reg_write(UC_ARM_REG_FPEXC,1 << 30)
        t.cpu.mem_map(0x31000000,0x200000)
        t.cpu.mem_write(GEOMETRY,struct.pack('<6I',800,480,0,0,800,480))
        t.width,t.height,t.pitch,t.surface = 800,480,1600,0x31100000
        self.times = []
        self.hashes = []

    def push(self, raw, packed, neon):
        from verify_ce_ddraw_output import WINDOW, GEOMETRY
        t = self.t
        pack = self.abi['packed_uyvy_rva' if packed else 'neon_uyvy_rva']
        t.cpu.mem_write(0x31000000,bytes(raw))
        start = perf_counter_ns()
        result = t.run(t.exports['I30DdrawPresentStatus'],
                       (WINDOW,GEOMETRY,0x31000000,t.safety,0,0x30000000+pack if neon else 0))
        self.times.append(perf_counter_ns()-start)
        if t.revoke_on_lock:
            assert result == 0 and not t.objects
            assert self.hashes[-1] == sha256(t.cpu.mem_read(t.surface,768000)).hexdigest()
            t.revoke_on_lock = False
            return
        assert result == 1
        self.hashes.append(sha256(t.cpu.mem_read(t.surface,768000)).hexdigest())


class Trial(Bench):
    def send_video(self, index):
        self.cpu_start = process_time_ns()
        super().send_video(index)

    def finish_frame(self, index):
        assert self.projected == index - int(self.revoke and index >= 6)
        if self.revoke and index == 6:
            assert self.camera_active and not self.overlay.t.objects
            self.camera_active = False
            self.overlay.t.safe_to_present = True
        self.cpu_frames.append(process_time_ns()-self.cpu_start)

    attempts = yields = declined = 0

    @property
    def revoke(self):
        return self.mode in ('revoke','revoke-dd','revoke-planar')

    def LocalAlloc(self, flags, size, *_):
        if self.mode == 'no-arena' and size == 4*1024*1024:
            self.declined += 1
            return 0
        return super().LocalAlloc(flags,size)

    def SetLastError(self, code, *_):
        self.event_error = code
        return 0

    def IsProcessorFeaturePresent(self, feature, *_):
        return int(self.mode != 'no-neon')

    def GetFileAttributesW(self, path, *_):
        if self.text(path).endswith('i30ddraw.dll'):
            return 0xffffffff if self.mode == 'no-provider' else 0x80
        return super().GetFileAttributesW(path)

    def CreateEventW(self, attrs, manual, initial, name, *_):
        if name and self.text(name).endswith('VID1.Experimental'):
            self.event_error = 0
            return 0x9006
        return super().CreateEventW(attrs, manual, initial, name)

    def CreateFileW(self, name, *args):
        if self.text(name) == 'VID1:':
            self.attempts += 1
        return super().CreateFileW(name, *args)

    def SendMessageTimeout(self, window, code, *args):
        if code == 0x8004:
            assert window == 0x9000 and args[3] == 100
            if self.overlay:
                self.overlay.t.yield_output()
            self.yields += 1
            return 1
        return super().SendMessageTimeout(window, code, *args)

    def SendMessageW(self, window, code, wp, msg, *_):
        assert (window, code, wp) == (0x9000, 0x4a, 0)
        tag, size, data = struct.unpack('<3I', self.cpu.mem_read(msg, 12))
        assert struct.unpack('<6I', self.cpu.mem_read(data, 24)) == (800,480,0,0,800,480)
        uyvy = self.mode in ('ff','vid','lost','revoke')
        assert (tag,size) == ((0x49335532,768024) if uyvy else (0x49335531,576024)), (tag,size)
        raw = self.cpu.mem_read(data+24, size-24)
        self.pixels.update(raw)
        if self.overlay:
            if self.mode == 'lost' and self.projected == 5:
                self.overlay.t.lose_surface = True
            if self.revoke and self.video_acks == 5:
                self.overlay.t.revoke_on_lock = True
                self.overlay.push(raw,uyvy,True)
                self.camera_active = True
                return 0
            self.overlay.push(raw,uyvy,self.mode != 'no-neon')
        self.hashes.append(sha256(raw).hexdigest())
        self.projected += 1
        return 1


def reference(frames):
    codec = decoder()
    refs = []
    for au in frames:
        frame, = codec.decode(av.Packet(au))
        raw = planar_bytes(frame)
        p = bytearray(768000)
        p[1::2] = raw[:384000]
        for i in range(2):
            q = raw[384000+i*96000:384000+(i+1)*96000]
            p[2*i::4] = b''.join(q[j:j+400]*2 for j in range(0,len(q),400))
        refs.append((sha256(raw).hexdigest(),sha256(p).hexdigest()))
    return refs


def run(args, mode, files, peer, frames, refs):
    dll = (args.base if mode in ('dd','neon','gdi','revoke-dd') else args.trial) / 'i30usb.dll'
    if mode in ('planar','revoke-planar') and args.planar:
        dll = args.planar / 'i30usb.dll'
    setting = {'neon': b'N', 'gdi': b'S', 'vid': b'X'}.get(mode,b'D')
    guest = Trial(dll, dict(files, **{'i30-aa-accel.opt':setting}), peer, frames, False, False)
    guest.mode, guest.hashes = mode, []
    guest.overlay = Overlay(args.provider,dll.parent) if args.provider else None
    guest.cpu_frames = []
    guest.on_frame = guest.finish_frame
    if args.pe:
        entry = load_pe(guest,args.pe,args.address)
    else:
        load_arm(guest.cpu, args.elf)
    start, cpu = perf_counter_ns(), process_time_ns()
    try:
        guest.attach()
    except Exception:
        print(mode,guest.log[-700:],list(struct.unpack('<6I',guest.cpu.mem_read(API+24,24))))
        raise
    elapsed, cost = perf_counter_ns()-start, process_time_ns()-cpu
    if args.pe:
        entry(0)
    peak, left, decoded, packed, owner, au = struct.unpack('<6I',guest.cpu.mem_read(API+24,24))
    n = len(frames)
    if mode in ('planar','revoke-planar'):
        assert guest.word(API+48) == 0
    assert guest.authenticated and guest.closed_gracefully and guest.input_bound
    assert not guest.allocations and not owner and not left and not any(guest.stack)
    assert bool(guest.task) == guest.exited
    assert all(record[2] for record in guest.handles.values())  # process-scope RenderPending
    assert [event[:3] for event in guest.touch_reports] == list(guest.gesture)
    assert len(guest.cpu_frames) == guest.video_acks == n
    assert guest.projected == n - int(guest.revoke)
    if guest.revoke:
        assert guest.overlay and len(guest.hashes) == 11
        refs = refs[:5] + refs[6:]
    assert guest.attempts == int(mode == 'vid'), guest.attempts
    assert bool(guest.declined) == (mode == 'no-arena')
    assert decoded == (n if mode in ('ff','vid','no-provider','lost','planar','revoke','revoke-planar') else 0)
    assert packed == (n if mode in ('ff','vid','lost','revoke') else 0)
    if mode in ('ff','vid','dd','no-neon','no-arena','lost','planar','revoke','revoke-dd','revoke-planar'):
        assert guest.hashes == [row[int(bool(packed))] for row in refs], guest.hashes
    if guest.revoke:
        assert guest.overlay.t.calls['create_draw'] == 2
    if mode == 'lost':
        assert guest.overlay and guest.overlay.t.calls['create_draw'] == 2
    if guest.overlay:
        assert not guest.overlay.t.objects
        if guest.hashes:
            assert guest.overlay.hashes == [row[1] for row in refs]
    return dict(presented=guest.projected,declined=guest.declined,provider_ns=guest.overlay.times if guest.overlay else [],mode=mode,dll=sha256(dll.read_bytes()).hexdigest(),wall_ns=elapsed,cpu_ns=cost,
                ack_ms=guest.frame_times,frame_cpu_ns=guest.cpu_frames,local_peak=guest.peak_bytes,elf_sample=peak,elf_left=left,
                ff_frames=decoded,packed=packed,au_copy=au,vid1_open_attempts=guest.attempts,
                named_latches=len(guest.handles),yields=guest.yields,hash=guest.pixels.hexdigest(),stages=dict(guest.stats))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('base','trial','elf','rom','openssl'):
        p.add_argument(name,type=Path)
    p.add_argument('--modes',nargs='+',choices=['dd','ff','neon','vid','gdi','no-neon','no-provider','no-arena','lost','planar','revoke','revoke-dd','revoke-planar'],default=['dd','ff','neon','vid','gdi','no-neon','no-provider'])
    p.add_argument('--pe',type=Path)
    p.add_argument('--provider',type=Path)
    p.add_argument('--planar',type=Path)
    p.add_argument('--address',type=lambda v:int(v,0),default=0x34000000)
    p.add_argument('--repeat',type=int,default=1)
    args = p.parse_args()
    if not __debug__:
        p.error('assertions required')
    if args.repeat < 1:
        p.error('At least one session is required')
    if any(mode in args.modes for mode in ('lost','planar','revoke','revoke-dd','revoke-planar')) and not args.provider:
        p.error('Overlay and planar tests require --provider')
    if 'no-arena' in args.modes and not args.pe:
        p.error('Arena allocation belongs to the PE decoder')
    if args.pe and sha256(args.pe.read_bytes()).hexdigest() not in (
            'bf6ab7a24754b679368e0839eb17aa043303db3697a399baa15468d86b754f76',
            '7476ab8809fcab21445810b6f6aa33667c90f021594e04310ce77d694257b9e3'):
        p.error('Review the decoder build before running a different PE')
    ce.FORMAT = args.rom
    frames = [f for f,_ in ce.stress_frames(30,12,motion=True)]
    refs = reference(frames)
    print(json.dumps(dict(provider=sha256(args.provider.read_bytes()).hexdigest() if args.provider else None,elf=None if args.pe else PIN,pe=sha256(args.pe.read_bytes()).hexdigest() if args.pe else None,address=args.address,input=sha256(b''.join(frames)).hexdigest(),sizes=list(map(len,frames)))),flush=True)
    with test_identity(args.openssl) as (cert,key,peer):
        pem = cert.read_bytes()
        pin = sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
        files = {'i30-aare.opt':b'1\n','i30-aare-ca.pem':pem,'i30-aare-client.pem':pem,
                 'i30-aare-client-key.pem':key.read_bytes(),'i30-aare-peer-sha256.txt':pin+b'\r\n'}
        for i in range(args.repeat):
            for mode in args.modes[::1 if i%2==0 else -1]:
                print(json.dumps(run(args,mode,files,peer,frames,refs)),flush=True)
