"""Sequential host-only comparison on identical Annex B access units. Never opens CE."""
import argparse
import json
import math
import platform
import struct
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from unittest.mock import patch

import av
import unicorn
from unicorn.arm_const import UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'src')]
import emulate_ce_usb as ce
import oasis_stock_core as stock
from sps15 import packets
from verify_ce_ffmpeg9 import Program, SOFT_DLL
from verify_ce_vid1_matrix import decoder, planar_bytes
from verify_ce_vid1_video import Vid1, PACKET


def digest(data):
    return sha256(data).hexdigest()


def stats(values):
    steady = values[1:]
    return dict(first=values[0], after_first_mean=sum(steady)/len(steady),
                after_first_median=median(steady), after_first_max=max(steady),
                after_first_p95=sorted(steady)[math.ceil(.95*len(steady))-1], raw=values)


def measure(samples, fn, *args):
    start = perf_counter_ns()
    result = fn(*args)
    samples.append((perf_counter_ns()-start)/1e6)
    return result


def scalar(cpu):
    cpu.reg_write(UC_ARM_REG_C1_C0_2, 0)
    cpu.reg_write(UC_ARM_REG_FPEXC, 0)


def check_planes(cpu, layout, expected):
    buf = bytearray()
    for i, (ptr, pitch) in enumerate(layout):
        w, h = (400, 240) if i else (800, 480)
        assert ptr and w <= pitch <= 4096
        plane = cpu.mem_read(ptr, (h-1)*pitch+w)
        for j in range(h):
            buf.extend(plane[j*pitch:j*pitch+w])
    assert len(buf) == 576000 and digest(buf) == expected


class Software(Vid1):
    def planar(self, ctx, geometry, data, *_):
        assert ctx == 1 and self.layout is None
        w, h, x, y, vw, vh = struct.unpack('<6I', self.cpu.mem_read(geometry, 24))
        assert (vw, vh) == (800, 480) and x+vw <= w and y+vh <= h
        self.layout = []
        for div in (1, 2, 2):
            pitch = w//div
            self.layout.append((data+(y//div)*pitch+x//div, pitch))
            data += pitch*(h//div)
        return 1


def h264bsd(args, aus, refs):
    sw = Software(args.arm, 'software-selected', 800, 480)
    scalar(sw.cpu)
    handle = sw.open_decoder()
    assert handle
    times = []
    for au, (expected, _) in zip(aus, refs):
        sw.layout = None
        sw.cpu.mem_write(PACKET, au)
        assert measure(times, sw.call, 'i30_video_push', handle, sw.target, PACKET, len(au)) == 1
        check_planes(sw.cpu, sw.layout, expected)
    sw.call('i30_video_close', handle)
    assert not (sw.allocations or sw.decodes or sw.neon_queries or sw.open_attempts)
    return dict(usb_sha256=digest((args.arm/'i30usb.dll').read_bytes()),
                push_to_planar_return_host_ms=stats(times))


class Integer(ce.Machine):
    case = 'scalar'
    timeout_us = Program.timeout_us
    instruction_limit = Program.instruction_limit
    LocalAlloc = Program.LocalAlloc
    LocalFree = Program.LocalFree
    OutputDebugStringW = Program.OutputDebugStringW


def ffmpeg(args, aus, refs):
    assert digest(args.ffmpeg.read_bytes()) == SOFT_DLL
    ff = Integer(args.ffmpeg, base=0x34000000)
    ff.allocations, ff.peak, ff.trace = {}, 0, []
    scalar(ff.cpu)
    ff.cpu.mem_map(PACKET, 0x200000)
    out = PACKET+0x100000
    entry = ff.pe.OPTIONAL_HEADER.AddressOfEntryPoint
    assert ff.run(entry, (ff.base, 1, 0)) == 1
    names = {s.name.decode(): s.address for s in ff.pe.DIRECTORY_ENTRY_EXPORT.symbols}
    assert ff.run(names['decoder_open']) == 0
    times, pack = [], []
    desc = ce.RAM+0x500
    for au, (expected, packed) in zip(aus, refs):
        ff.cpu.mem_write(PACKET, au)
        assert measure(times, ff.run, names['decoder_step'], (PACKET, len(au), desc)) == 0
        p = struct.unpack('<8I', ff.cpu.mem_read(desc, 32))
        assert p[:2] == (800, 480)
        check_planes(ff.cpu, zip(p[2:5], p[5:]), expected)
        assert measure(pack, ff.run, names['decoder_pack'], (out, 768000, 1600)) == 1
        assert digest(ff.cpu.mem_read(out, 768000)) == packed
    assert ff.run(names['decoder_close']) == 0
    assert ff.run(entry, (ff.base, 0, 0)) == 1 and not ff.allocations
    return dict(scalar_sha256=SOFT_DLL, step_host_ms=stats(times),
                pack_uyvy_host_ms=stats(pack), step_plus_pack_host_ms=stats(
                    [x+y for x, y in zip(times, pack)]), peak_localalloc=ff.peak)


class Driver:
    def __init__(self, aus, lib):
        self.aus, self.lib = aus, lib
        self.times, self.cycles = [], []

    def __call__(self, inputs, decode):
        for size in inputs:
            assert self.expected == self.aus[len(self.times)]
            start = self.lib.get_cycle(self.cpu)
            reply = measure(self.times, decode, size)
            self.cycles.append(self.lib.get_cycle(self.cpu)-start)
            assert reply['io'] == (1, 0) and reply['status'] == 0
            assert reply['submitted'] == reply['consumed'] == size


def dsp(args, aus, refs):
    lib = stock.bind(args.lib)
    driver = Driver(aus, lib)
    new = lib.new

    def record_cpu(bus):
        driver.cpu = new(bus)
        return driver.cpu

    lib.new = record_cpu
    with tempfile.TemporaryDirectory() as tmp, patch.object(stock, 'bind', return_value=lib):
        stream = Path(tmp)/'input.264'
        stream.write_bytes(b''.join(aus))
        r = stock.run(argparse.Namespace(bridge=args.bridge, lib=args.lib, pa=0x60100000,
                      cycles=40000000*len(aus), request=None, follow=True, query=True,
                      model=True, low=True, explore=True, stream=stream, frames=len(aus),
                      width=800, height=480, dump=None, dmb_driver=driver))
    assert not r['faults'] and r['arm_result'] == 1 and r['vid']['init'] == (1, 0)
    assert len(r['frames']) == len(driver.times) == len(aus)
    for i, (f, (expected, packed)) in enumerate(zip(r['frames'], refs)):
        assert f['i420_sha256'] == expected
        assert f['sha'] == packed if i else f['black']
    return dict(engine_sha256=digest(args.lib.read_bytes()), bridge_sha256=stock.SHA,
                ioctl_return_host_ms=stats(driver.times), modeled_cycles=stats(driver.cycles),
                boot_init_cycles=r['cycles']-sum(driver.cycles),
                qdma_bytes_including_init=sum(a*b for _, _, _, a, b in r['dma']),
                packed_frames_after_black=len(aus)-1)


def main():
    if not __debug__:
        raise RuntimeError('assertions required')
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('arm', 'ffmpeg', 'rom', 'lib', 'bridge'):
        p.add_argument('--'+key, required=True, type=Path)
    p.add_argument('--count', type=int, default=4)
    p.add_argument('--stream', type=Path)
    p.add_argument('--only', choices=['h264bsd', 'ffmpeg', 'dsp'])
    args = p.parse_args()
    if args.count < 2:
        p.error('need startup and subsequent frames')
    ce.FORMAT = args.rom
    data = args.stream.read_bytes() if args.stream else b''.join(packets(31, 30, args.count))
    parser = decoder()
    aus = [bytes(a) for a in (parser.parse(data)+parser.parse(None))[:args.count]]
    assert len(aus) == args.count and all(0 < len(au) < 0x100000 for au in aus)
    reference = decoder()
    refs = []
    for au in aus:
        frame, = reference.decode(av.Packet(au))
        assert (frame.width, frame.height) == (800, 480) and not frame.is_corrupt
        planar = planar_bytes(frame)
        packed = bytearray(768000)
        packed[1::2] = planar[:384000]
        for y in range(480):
            j = (y//2)*400
            packed[1600*y:1600*(y+1):4] = planar[384000+j:384400+j]
            packed[1600*y+2:1600*(y+1):4] = planar[480000+j:480400+j]
        refs.append((digest(planar), digest(packed)))
    assert not reference.decode(None)
    report = dict(host=platform.platform(), python=platform.python_version(),
                  unicorn=unicorn.__version__, av=av.__version__, au_sha256=list(map(digest, aus)),
                  stream_sha256=digest(b''.join(aus)), i420_sha256=[r[0] for r in refs],
                  scope='Sequential host emulation only. Unequal interpreter and API costs. '
                        'DSP includes ARM queue replay, packing and modeled DMA. '
                        'No timing of display, input staging, reference checks or initialization. '
                        'No hardware speedup, real-time rate or power inference.')
    for fn in (h264bsd, ffmpeg, dsp):
        if not args.only or fn.__name__ == args.only:
            report[fn.__name__] = fn(args, aus, refs)
            print(fn.__name__, 'verified', len(aus), file=sys.stderr, flush=True)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
