"""Offline .061 DSP execution using external tic6x-emu. Never opens a device."""
import argparse
import ctypes as C
import hashlib
import json
import struct
from collections import deque
from pathlib import Path

import pefile

BASE = 0x83c00000
SIZE = 0x400000
SHA = '4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'
P, U, Q = C.c_void_p, C.c_uint32, C.c_uint64
Read = C.CFUNCTYPE(U, P, U, U)
Write = C.CFUNCTYPE(None, P, U, U, U)
Watch = C.CFUNCTYPE(None, P, P, U, U, U)


class Bus(C.Structure):
    _fields_ = [('opaque', P), ('read', Read), ('write', Write)]


def image(path):
    # Terra 37fcceb tools/oasis_dsp_image_evidence.py, with runtime checks.
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError('unexpected bridge digest')
    pe = pefile.PE(data=data, fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    rows = list(struct.iter_unpack('<III', pe.get_data(0x10254410-base, 51*12)))
    if len(rows) != 51 or rows.pop() != (0, 0, 0):
        raise ValueError('invalid terminator')
    ram = bytearray(SIZE)
    end = BASE
    for dst, n, src in sorted(rows):
        raw = pe.get_data(src-base, n)
        if not end <= dst < dst+n <= BASE+SIZE or len(raw) != n:
            raise ValueError('invalid segment')
        ram[dst-BASE:dst-BASE+n] = raw
        end = dst+n
    return ram


def bind(path):
    lib = C.CDLL(str(path.resolve()))
    def api(name, result, *args):
        fn = getattr(lib, 'c6x_'+name)
        fn.restype, fn.argtypes = result, (P, *args)
        setattr(lib, name, fn)
    api('new', P)
    api('free', None)
    api('set_isa', None, U)
    api('reset', None, U)
    api('map_ram', None, U, U, P)
    api('get_pc', U)
    api('get_exec_pc', U)
    api('get_reg', U, U)
    api('get_creg', U, U)
    api('get_cycle', Q)
    api('trap_pc', U)
    api('step', U, Q, C.POINTER(Q))
    api('watch_writes', None, U, U, Watch, P)
    return lib


def run(args):
    session = execute(args)
    try:
        next(session)
    except StopIteration as done:
        return done.value
    finally:
        session.close()
    raise RuntimeError('unexpected live guest')


def execute(args, guest=None):
    if not __debug__:
        raise RuntimeError('stock ARM fixtures require assertions')
    if getattr(args, 'query', False) and not (0 < args.width <= 800 and 0 < args.height <= 480
                                              and not (args.width | args.height) & 1):
        raise ValueError('invalid geometry')
    ram = image(args.bridge)

    lib = bind(args.lib)
    events, checkpoints, faults = [], [], []
    tail = deque(maxlen=12)
    # SPRUF98Y SYSC_LICFG0, TPCC_PID (unknown RTL/minor assumed 0), CCCFG.
    regs = {0x01c20040: 0, 0x01c00000: 0x40010300, 0x01c00004: 0x03313425}
    import oasis_mmu_boot
    pa = args.pa
    mapped = pefile.PE(data=args.bridge.read_bytes()).get_memory_mapped_image()
    queue = (C.c_uint8 * 65536)()
    if guest is None:
        arm = oasis_mmu_boot.replay(mapped, pa)
        request = int(arm['writes']['image'][-1][1], 16) if args.request is None else args.request
        struct.pack_into('<I', ram, 0x800, request)
        header = bytes.fromhex(arm['queue_header_hex'])
        queue[:len(header)] = header
        inbox = [int(arm['writes']['mailbox'][-1][1], 16)]
    else:
        ram[:] = guest.mem_read(BASE, SIZE)
        queue[:] = bytes(guest.mem_read(pa, len(queue)))
        inbox = [pa]
    commands = []
    posted = None
    outbox = []
    transfers = []
    regions = []
    proof = getattr(args, 'surface', None)
    audit = getattr(args, 'qdma_audit', None)
    if getattr(args, 'ownership', False):
        if getattr(args, 'licfg_reset', False):
            # SPRUF98Y table 14-559, reserved bits only. Never set bits 8 or 15.
            regs[0x01c20040] = 0xf0
        if hasattr(lib, 'oasis36_begin'):
            lib.oasis36_begin.argtypes = [C.c_uint32]
            lib.oasis36_begin.restype = None
            lib.oasis36_begin(pa)
        elif pa != 0x60100000:
            raise ValueError('variable queue requires matching observer')
    if audit:
        from oasis_qdma24 import IPR, ICR, CACHE

    def region(addr, size):
        for base, backing in regions:
            if base <= addr and addr+size <= base+len(backing):
                return C.addressof(backing) + (addr-base)
        raise ValueError(hex(addr))

    def dma(trigger, ch):
        opt, src, ab, dst, stride, link, cidx, cc = [
            regs.get(i) for i in range(trigger-28, trigger+1, 4)]
        if (opt not in (0x8010020c | ch << 12, 0x8010040c | ch << 12) or cc != 1 or link != 65535
                or regs.get(0x01c00200+4*ch) != (trigger & 0xfff)):
            raise ValueError('unsupported transfer')
        a, b = ab & 65535, ab >> 16
        if not 1 <= b <= 4096 or a*b > 0x400000:
            raise ValueError('invalid length')
        si, di = struct.unpack('<hh', struct.pack('<I', stride))
        if a:
            if proof:
                proof.check_dma_rows(dst, a, b, di)
            rows = [(region(dst+k*di, a), region(src+k*si, a)) for k in range(b)]
            probe = getattr(args, 'dma_probe', None) if proof and proof.active else None
            split = probe and getattr(args, 'split_dma_probe', False)
            if probe and not split:
                probe(dst, a, b)
            for k, (d, r) in enumerate(rows):
                if split and not k and a >= 2:
                    # Stop at a real byte boundary in the private DSP mapping.
                    # Completion for this transfer has not been posted.
                    cut = a//2
                    proof.dma(dst, cut)
                    C.memmove(d, r, cut)
                    probe(dst, a, b)
                    proof.dma(dst+cut, a-cut)
                    C.memmove(d+cut, r+cut, a-cut)
                else:
                    if proof:
                        proof.dma(dst+k*di, a)
                    C.memmove(d, r, a)
        if audit:
            if hasattr(audit, 'descriptor'):
                audit.descriptor(ch, opt, regs[0x01c20040], src, dst, a, b, si, di, lib.get_exec_pc(cpu))
            audit.transfer(ch, regs.get(IPR, 0), a*b)
        transfers.append([ch, hex(src), hex(dst), a, b])
        regs[0x01c02268] = regs.get(0x01c02268, 0) | (1 << ch)

    observe80 = getattr(args, 'observe80', None)

    def access(addr, width, value=None):
        if observe80 is not None:
            observe80(addr, width, value, lib.get_exec_pc(cpu))
        event = None
        if len(events) < 3000:
            event = [hex(lib.get_exec_pc(cpu)), hex(addr), width,
                     'read' if value is None else hex(value)]
            events.append(event)
        if audit and addr == 0x01c20040 and width == 4 and hasattr(audit, 'licfg'):
            audit.licfg(regs[addr], value, lib.get_exec_pc(cpu))
        if audit and args.model and width == 4 and (addr in (IPR, ICR) or addr in CACHE):
            seen = audit.access(addr, value, regs.get(IPR, 0), lib.get_exec_pc(cpu))
            if seen is not None and addr in regs:
                return seen
        if args.model and width == 4 and value is None and addr in regs:
            return regs[addr]
        if args.model and (0x01848000 <= addr < 0x01848400 or addr in (0x01840000, 0x01840020, 0x01840040, 0x01800104, 0x01800108, 0x0180010c, 0x01c20040)) and width == 4:
            if value is not None:
                regs[addr] = value
            if addr in regs:
                return regs[addr]
        if getattr(args, 'explore', False) and addr == 0x01c40012 and width == 1:
            if value is not None:
                regs[addr] = value
            return regs.get(addr, 0)
        if addr == 0x48094044 and width == 4 and value is not None:
            if proof and proof.active:
                proof.seal()
            if audit:
                audit.seal(regs.get(IPR, 0), lib.get_exec_pc(cpu))
                if hasattr(audit, 'at_reply'):
                    audit.at_reply(regs[0x01c20040], lib, pa)
            outbox.append(value)
            return
        if addr in (0x48094108, 0x4809410c) and width == 4:
            if value is None:
                return regs.get(addr, 0)
            regs[addr] = value if addr & 4 else regs.get(addr, 0) & ~value
            return
        if addr == 0x480940c0 and width == 4 and value is None:
            return len(inbox)
        if addr == 0x48094040 and width == 4 and value is None and inbox:
            return inbox.pop()
        if args.model and addr in (0x01844000, 0x01844004, 0x01844010, 0x01844014, 0x01844018, 0x0184401c, 0x01845004) and width == 4:
            if value is None:
                return 0
            regs[addr] = 0 if addr & 4 else value
            return
        if args.model and (0x01c00100 <= addr <= 0x01c00260 or
                           addr in (0x01c00314, 0x01c00348, 0x01c0034c, 0x01c00384,
                                    0x01c01094, 0x01c02270, 0x01c02288, 0x01c0228c)
                           or 0x01c04800 <= addr < 0x01c04880) and width == 4:
            if value is None:
                return 0
            regs[addr] = value
            if addr == 0x01c02270:
                regs[0x01c02268] = regs.get(0x01c02268, 0) & ~value
            # QDMA channels 0..3, CCNT trigger, synchronous AB transfer.
            if addr in range(0x01c0481c, 0x01c04880, 32):
                ch = (addr - 0x01c0481c) // 32
                try:
                    dma(addr, ch)
                except Exception as err:
                    if event is None:
                        event = [hex(lib.get_exec_pc(cpu)), hex(addr), width,
                                 'read' if value is None else hex(value)]
                    faults.append(event + [str(err)])
            return
        if (getattr(args, 'low', False) and
                (lib.get_exec_pc(cpu), addr) in ((0x83f08058, 10), (0x83f08068, 12))) and width == 2 and value == 0:
            return
        if event is None:
            event = [hex(lib.get_exec_pc(cpu)), hex(addr), width,
                     'read' if value is None else hex(value)]
        faults.append(event)
        return 0

    @Watch
    def watch(core, ctx, addr, value, width):
        if len(events) < 3000:
            events.append([hex(lib.get_exec_pc(core)), hex(addr), width, hex(value)])

    bus = Bus(None, Read(lambda _, a, n: access(a, n)),
              Write(lambda _, a, v, n: access(a, n, v)))
    cpu = lib.new(C.byref(bus))
    if not cpu:
        raise MemoryError()
    try:
        backing = (C.c_uint8 * SIZE).from_buffer(ram)
        lib.set_isa(cpu, 2)
        lib.map_ram(cpu, BASE, SIZE, backing)
        lib.map_ram(cpu, pa, len(queue), queue)
        l1d = (C.c_uint8 * 0xc000)()
        lib.map_ram(cpu, 0x10f04000, len(l1d), l1d)
        lib.reset(cpu, BASE)
        lib.watch_writes(cpu, BASE+0x800, BASE+0x80f, watch, None)
        count = Q()
        def advance(until):
            reason = 'budget'
            while not outbox:
                i = lib.get_cycle(cpu)
                if i >= until:
                    break
                pc = lib.get_pc(cpu)
                tail.append(hex(pc))
                if not BASE <= pc < BASE+SIZE:
                    reason = 'unmapped PC'
                    break
                if pc in (BASE, 0x83f21ac0, 0x83f21afc, 0x83ef8dd4, 0x83f21b04) and len(checkpoints)<10:
                    checkpoints.append([i, hex(pc), *[hex(lib.get_reg(cpu, r)) for r in (32,35,36,46,47)],
                                        hex(lib.get_creg(cpu, 1)), hex(lib.get_creg(cpu, 4))])
                # Batch only the known initialization loop. Every cycle still executes.
                chunk = min(900000, until-i) if i == 42000 and pc in range(0x83f219c0, 0x83f219e0) else 1
                if pc == 0x83daa08e and lib.get_reg(cpu, 38) >= 0x82800000:
                    chunk = min(512, until-i)
                if len(commands) >= 5 or guest is not None and i >= 980000:
                    chunk = min(512, until-i)
                stop = lib.step(cpu, chunk, C.byref(count))
                if faults or stop:
                    reason = 'unmodeled bus' if faults else ['budget','idle','undef','hook','fault'][stop]
                    break
                if not args.follow and not getattr(args, "query", False) and ram[0x804:0x808] != bytes(4):
                    reason = 'response changed'
                    break
            return reason

        if guest is not None:
            # Transfer only completed stock stores. The CE guest owns the ARM
            # side of the ring and publishes each new request via mailbox 0.
            reason = advance(980000)
            if faults or reason != 'budget' or inbox or outbox or regs.get(0x4809410c) != 1:
                raise ValueError((reason, faults[:1], events[-2:]))
            if not any(e[:2] == ['0x83d992a4','0x83c00804'] for e in events):
                raise ValueError('missing firmware store')
            inspect_boot = getattr(args, 'inspect_boot', None)
            if inspect_boot:
                inspect_boot(dict(regs))
            guest.mem_write(BASE+0x804, bytes(ram[0x804:0x808]))
            pool = None
            message = yield None
            while True:
                tag = args.current_tag
                if audit:
                    audit.start(tag)
                video = tag in (0xb00, 0xb01, 0x802, 0x803, 0x804)
                # .061 stock TV uses a second stream before VID decode.
                # Only the isolated tuner bench can opt in. Execute the
                # original C64x+ consumer with the same bounded RAM map.
                if getattr(args, 'stock_tdmb', False) and tag in (
                        0xb02, 0xb03, 0xc02, 0xc03):
                    video = True
                if tag != 0xa00 and not (video and args.video_guest):
                    raise ValueError(('unsupported guest command', hex(tag)))
                if video and pool is None:
                    pool = args.arena
                    if pool is not guest.oasis_arena or len(pool) != 0x1400000:
                        raise ValueError('unverified guest pool')
                    lib.map_ram(cpu, 0x82800000, len(pool), pool)
                    regions.extend([(0x82800000, pool), (0x10f04000, l1d)])
                if proof and tag == 0x803:
                    proof.install(lib, cpu, Watch)
                queue[:] = bytes(guest.mem_read(pa, len(queue)))
                inbox.append(message)
                regs[0x48094108] = 1
                before = lib.get_cycle(cpu)
                reason = advance(before+(50000000 if video else 2000000))
                if faults or inbox or len(outbox) != 1 or reason != 'budget':
                    raise ValueError((reason, faults[:1], list(tail)))
                # Sync uses the paused guest arena. Independent uses private
                # memory and must validate the handoff before raising an IRQ.
                args.transactions.append((tag, lib.get_cycle(cpu)-before, len(transfers)))
                transfers.clear()
                guest.mem_write(pa, bytes(queue))
                message = yield outbox.pop()

        def transact(data, previous, slot):
            size = len(previous)
            nonlocal posted, reason
            from oasis_post import post, receive
            from oasis_mmu_boot import QUEUE
            if inbox or faults or regs.get(0x4809410c) != 1:
                raise ValueError('mailbox not ready')
            word, posted = post(queue, pa, data, args.bridge, reuse=0xc68 if commands else None)
            inbox.append(word)
            regs[0x48094108] = 1
            cmd = int.from_bytes(data[:2], 'little')
            row = dict(data=data.hex(), cmd=hex(cmd), tx=len(data), rx=size)
            commands.append(row)
            if proof and cmd == 0x803:
                proof.begin(int.from_bytes(data[4:8], 'little'))
                proof.install(lib, cpu, Watch)
            reason = advance(args.cycles)
            if faults or len(outbox) != 1:
                raise InterruptedError()
            if proof and cmd == 0x803:
                row['coverage'] = proof.finish()
            tag, words, ptr = receive(queue, pa, outbox.pop(), args.bridge)
            off = ptr - QUEUE
            if not (tag == cmd | 0x4000 and 0 <= off <= len(queue)-2*words and 2*words >= size):
                raise ValueError((tag, words, hex(ptr)))
            # Replay OEM wait/wakeup and reply copy with the actual returned descriptor.
            from verify_gd13my_bridge10 import Bridge
            full = bytes(queue[off:off+2*words])
            ok, payload = Bridge(mapped).transaction(data, previous, slot, full, tag, 1, words)
            if not ok or payload != struct.pack('<I', tag) + full[4:size]:
                raise ValueError(('bridge reply copy', ok, size, words))
            row.update(tag=hex(tag), words=words, offset=hex(off), prefix=payload[:60].hex())
            reason = 'mailbox reply'
            return payload

        vid = None
        frames = []
        if getattr(args, 'query', False):
            pool = (C.c_uint8 * 0x1400000)()
            lib.map_ram(cpu, 0x82800000, len(pool), pool)
            regions.extend([(0x82800000, pool), (0x10f04000, l1d)])
            def inputs():
                if not args.stream:
                    return
                import av
                parser = av.CodecContext.create('h264', 'r')
                reference = av.CodecContext.create('h264', 'r')
                reference.thread_count = 1
                for packet in (parser.parse(args.stream.read_bytes()) + parser.parse(None))[:args.frames]:
                    frame, = reference.decode(packet)
                    if (frame.width, frame.height, frame.format.name) != (args.width, args.height, 'yuv420p'):
                        raise ValueError('expected matching progressive I420 reference')
                    packet = bytes(packet)
                    if not 0 < len(packet) < 0x100000:
                        raise ValueError('invalid AU size')
                    C.memset(C.addressof(pool)+0xe00000, 0, 0x100000)
                    C.memmove(C.addressof(pool)+0xe00000, packet, len(packet))
                    C.memset(C.addressof(pool)+0xf00000, 0xa5, 0x200000)
                    if getattr(args, 'dmb_driver', None):
                        args.dmb_driver.surface = memoryview(pool).cast('B')[0xf00000:0xf00000+args.width*args.height*2]
                        args.dmb_driver.expected = packet
                    first = len(transfers)
                    yield len(packet)
                    out = C.string_at(C.addressof(pool)+0xf00000, args.width*args.height*2)
                    frames.append(dict(sha=hashlib.sha256(out).hexdigest(),
                                       black=out == bytes((128,16))*(len(out)//2),
                                       distinct=len(set(out))))
                    def plane(p):
                        raw = bytes(p)
                        return b''.join(raw[k*p.line_size:k*p.line_size+p.width] for k in range(p.height))
                    y, u, v = map(plane, frame.planes)
                    uv = bytearray(len(y))
                    step = args.width//2
                    for r in range(args.height):
                        j = (r//2)*step
                        uv[r*args.width:(r+1)*args.width:2] = u[j:j+step]
                        uv[r*args.width+1:(r+1)*args.width:2] = v[j:j+step]
                    # Compare the reconstructed planes before the firmware's output stage.
                    # The padded layout is inferred only for these observed transfers.
                    rows = transfers[first:]
                    pitch = args.width + 48
                    reconstructed = []
                    for channel, ref, offset, name in ((0, y, 24, 'internal_y_errors'),
                                                       (1, u, 12, 'internal_u_errors'),
                                                       (1, v, pitch//2+12, 'internal_v_errors')):
                        strips = [int(dst, 16) for ch, src, dst, n, b in rows
                                  if ch == channel and 0x10f04000 <= int(src,16) < 0x10f10000
                                  and b == 1 and n == pitch*(16 >> channel)]
                        if len(strips) != (args.height+15)//16:
                            break
                        width = args.width >> channel
                        decoded = b''.join(C.string_at(region(addr+offset+k*pitch, width),
                                                       width) for addr in strips
                                           for k in range(16 >> channel))[:len(ref)]
                        reconstructed.append(decoded)
                        frames[-1][name] = sum(a != b for a,b in zip(ref,decoded))
                    if len(reconstructed) == 3:
                        planar = b''.join(reconstructed)
                        frames[-1]['i420_sha256'] = hashlib.sha256(planar).hexdigest()
                        if args.dump:
                            with args.dump.with_suffix('.%d.i420' % len(frames)).open('xb') as f:
                                f.write(planar)
                    frames[-1].update(y_errors=sum(a != b for a,b in zip(y, out[1::2])),
                                      uv_errors=sum(a != b for a,b in zip(uv, out[::2])))
                    if (getattr(args, 'plane', None) and len(frames) > 1 and
                            not frames[-1]['y_errors'] and not frames[-1]['uv_errors']):
                        from oasis_scanout import capture
                        path = args.dump.with_suffix('.%d.png' % len(frames)) if args.dump else None
                        frames[-1]['lcd'] = capture(pool, args.width, args.height, args.plane, path)
                    if args.dump:
                        with args.dump.with_suffix('.%d.uyvy' % len(frames)).open('xb') as f:
                            f.write(out)
            reason = advance(min(args.cycles, 980000))
            if not faults and not inbox and regs.get(0x4809410c) == 1:
                from oasis_video import drive
                try:
                    vid = drive(args, transact, inputs())
                except InterruptedError:
                    pass
        else:
            reason = advance(args.cycles)
        def exchange(request):
            if request != struct.unpack_from('<I', ram, 0x800)[0]:
                raise ValueError('mismatched ARM request')
            return struct.unpack_from('<I', ram, 0x804)[0]

        accepted = None
        if not faults and request == 0xabcd5678:
            accepted = oasis_mmu_boot.replay(mapped, pa, exchange)['arm_result']
        return dict(exploratory_sysreg=getattr(args, 'explore', False),
                    ignored_zero_stores=getattr(args, 'low', False), dma=transfers, frames=frames, vid=vid, commands=commands, posted=posted, tx=queue[0x24], rx=queue[0x54],
                    entry=bytes(queue[0x1068:0x1074]).hex(), arm_result=accepted, reason=reason, cycles=lib.get_cycle(cpu), pc=hex(lib.get_pc(cpu)),
                    trap=hex(lib.trap_pc(cpu)), tail=list(tail), checkpoints=checkpoints,
                    fields='step PC B0 B3 B4 B14 B15 CSR IER', events=events,
                    faults=faults, modeled_peripherals=args.model,
                    shared=list(map(hex, struct.unpack_from('<4I', ram, 0x800))))
    finally:
        lib.free(cpu)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bridge', type=Path, required=True)
    parser.add_argument('--lib', type=Path, required=True)
    parser.add_argument('--request', type=lambda x: int(x, 0))
    parser.add_argument('--cycles', type=int, default=30000000)
    parser.add_argument('--model', action='store_true')
    parser.add_argument('--pa', type=lambda x: int(x, 0), choices=(0x60100000, 0x60210000), default=0x60100000)
    parser.add_argument('--low', action='store_true')
    parser.add_argument('--explore', action='store_true')
    parser.add_argument('--frames', type=int, default=1)
    parser.add_argument('--plane', type=int, choices=(1, 2))
    parser.add_argument('--dump', type=Path)
    parser.add_argument('--stream', type=Path)
    parser.add_argument('--width', type=int, default=800)
    parser.add_argument('--height', type=int, default=480)
    parser.add_argument('--query', action='store_true')
    parser.add_argument('--follow', action='store_true')
    opts = parser.parse_args()
    if opts.stream and not opts.query or opts.dump and not opts.stream:
        parser.error('--dump requires --stream and --stream requires --query')
    print(json.dumps(run(opts)))
