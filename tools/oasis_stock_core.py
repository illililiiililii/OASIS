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
    ram = image(args.bridge)

    lib = bind(args.lib)
    events, checkpoints, faults = [], [], []
    tail = deque(maxlen=12)
    # SPRUF98Y SYSC_LICFG0, TPCC_PID (unknown RTL/minor assumed 0), CCCFG.
    regs = {0x01c20040: 0, 0x01c00000: 0x40010300, 0x01c00004: 0x03313425}
    import oasis_mmu_boot
    pa = args.pa
    mapped = pefile.PE(data=args.bridge.read_bytes()).get_memory_mapped_image()
    arm = oasis_mmu_boot.replay(mapped, pa)
    request = int(arm['writes']['image'][-1][1], 16) if args.request is None else args.request
    struct.pack_into('<I', ram, 0x800, request)
    queue = (C.c_uint8 * 65536)()
    header = bytes.fromhex(arm['queue_header_hex'])
    queue[:len(header)] = header
    inbox = [int(arm['writes']['mailbox'][-1][1], 16)]

    def access(addr, width, value=None):
        event = [hex(lib.get_exec_pc(cpu)), hex(addr), width,
                 'read' if value is None else hex(value)]
        if len(events) < 3000:
            events.append(event)
        if args.model and width == 4 and value is None and addr in regs:
            return regs[addr]
        if args.model and (0x01848000 <= addr < 0x01848400 or addr in (0x01840000, 0x01840020, 0x01840040, 0x01800104, 0x01800108, 0x0180010c, 0x01c20040)) and width == 4:
            if value is not None:
                regs[addr] = value
            if addr in regs:
                return regs[addr]
        if addr in (0x48094108, 0x4809410c) and width == 4:
            if value is None:
                return regs.get(addr, 0)
            regs[addr] = value if addr & 4 else regs.get(addr, 0) & ~value
            return
        if addr == 0x480940c0 and width == 4 and value is None:
            return len(inbox)
        if addr == 0x48094040 and width == 4 and value is None and inbox:
            return inbox.pop()
        if args.model and addr in (0x01844010, 0x01844014, 0x01844018, 0x0184401c) and width == 4:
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
            # Only the observed four zero-length QDMA dummy transfers.
            if addr in range(0x01c0481c, 0x01c04880, 32):
                ch = (addr - 0x01c0481c) // 32
                if (regs.get(addr-28) == 0x8010020c | (ch << 12)
                        and regs.get(addr-20) == 0x10000 and value == 1
                        and regs.get(0x01c00200+4*ch) == (addr & 0xfff)):
                    regs[0x01c02268] = regs.get(0x01c02268, 0) | (1 << ch)
                else:
                    faults.append(event)
            return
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
        reason = 'budget'
        while lib.get_cycle(cpu) < args.cycles:
            i = lib.get_cycle(cpu)
            pc = lib.get_pc(cpu)
            tail.append(hex(pc))
            if not BASE <= pc < BASE+SIZE:
                reason = 'unmapped PC'
                break
            if pc in (BASE, 0x83f21ac0, 0x83f21afc, 0x83ef8dd4, 0x83f21b04) and len(checkpoints)<10:
                checkpoints.append([i, hex(pc), *[hex(lib.get_reg(cpu, r)) for r in (32,35,36,46,47)],
                                    hex(lib.get_creg(cpu, 1)), hex(lib.get_creg(cpu, 4))])
            # Batch only the known initialization loop. Every cycle still executes.
            chunk = min(900000, args.cycles-i) if i == 42000 and pc in range(0x83f219c0, 0x83f219e0) else 1
            stop = lib.step(cpu, chunk, C.byref(count))
            if faults or stop:
                reason = 'unmodeled bus' if faults else ['budget','idle','undef','hook','fault'][stop]
                break
            if not args.follow and ram[0x804:0x808] != bytes(4):
                reason = 'response changed'
                break
        def exchange(request):
            if request != struct.unpack_from('<I', ram, 0x800)[0]:
                raise ValueError('mismatched ARM request')
            return struct.unpack_from('<I', ram, 0x804)[0]

        accepted = None
        if not faults and request == 0xabcd5678:
            accepted = oasis_mmu_boot.replay(mapped, pa, exchange)['arm_result']
        return dict(arm_result=accepted, reason=reason, cycles=lib.get_cycle(cpu), pc=hex(lib.get_pc(cpu)),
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
    parser.add_argument('--cycles', type=int, default=1020000)
    parser.add_argument('--model', action='store_true')
    parser.add_argument('--pa', type=lambda x: int(x, 0), choices=(0x60100000, 0x60210000), default=0x60100000)
    parser.add_argument('--follow', action='store_true')
    print(json.dumps(run(parser.parse_args())))
