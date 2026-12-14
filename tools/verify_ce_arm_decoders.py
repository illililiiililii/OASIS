"""Isolated ARM decoder comparison. Never loads ELF into CE or a vehicle."""
import argparse
import json
import struct
from hashlib import sha256
from pathlib import Path
from time import perf_counter

import av
from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import (UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC, UC_ARM_REG_R0,
                               UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_CPU_ARM_CORTEX_A8)
import emulate_ce_usb as ce
from verify_ce_vid1_matrix import fixture, decoder, planar_bytes, SIZES, StreamProbe

STOP, DATA, PLANES = 0x800000, 0x900000, 0xa00000


class TimedProbe(StreamProbe):
    instruction_limit = 0
    timeout_us = 180000000

    def planar(self, *args):
        self.arrived = perf_counter()
        return super().planar(*args)


class FFmpeg:
    def __init__(self, elf):
        self.cpu = cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
        cpu.mem_map(0x1000, 0x2800000 - 0x1000)
        cpu.reg_write(UC_ARM_REG_C1_C0_2, 0xf00000)
        cpu.reg_write(UC_ARM_REG_FPEXC, 1 << 30)
        with elf.open('rb') as f:
            image = ELFFile(f)
            for seg in image.iter_segments():
                if seg['p_type'] == 'PT_LOAD':
                    assert 4096 <= seg['p_vaddr'] < seg['p_vaddr'] + seg['p_memsz'] < STOP
                    cpu.mem_write(seg['p_vaddr'], seg.data())
            self.address = {s.name: s['st_value'] for s in image.get_section_by_name('.symtab').iter_symbols()
                            if s.name and s['st_value']}
        self.peak = 0

    def call(self, name, *args):
        c = self.cpu
        c.reg_write(UC_ARM_REG_SP, 0xf00000)
        c.reg_write(UC_ARM_REG_LR, STOP)
        for i, arg in enumerate(args):
            c.reg_write(UC_ARM_REG_R0 + i, arg)
        try:
            c.emu_start(self.address[name], STOP, timeout=180000000)
        finally:
            if c.reg_read(UC_ARM_REG_PC) != STOP:
                pc = c.reg_read(UC_ARM_REG_PC)
                print(name, hex(pc), max((v, k) for k, v in self.address.items() if v <= pc))
        assert c.reg_read(UC_ARM_REG_PC) == STOP
        return c.reg_read(UC_ARM_REG_R0)

    def pack_frame(self, w, h, ref):
        dst, pitch = 0xb00000, 2*w + 32
        size = pitch*(h-1) + 2*w
        expected = bytearray(b'\xa5' * (size+64))
        self.cpu.mem_write(dst, bytes(expected))
        assert self.call('decoder_pack', dst+32, size-1, pitch) == 0
        assert self.cpu.mem_read(dst, len(expected)) == expected
        start = perf_counter()
        assert self.call('decoder_pack', dst+32, size, pitch) == 1
        elapsed = round((perf_counter()-start)*1000, 3)
        for row in range(h):
            a = 32 + row*pitch
            u = w*h + (row//2)*(w//2)
            v = u + w*h//4
            expected[a:a+2*w:4] = ref[u:u+w//2]
            expected[a+2:a+2*w:4] = ref[v:v+w//2]
            expected[a+1:a+2*w:2] = ref[row*w:(row+1)*w]
        assert self.cpu.mem_read(dst, len(expected)) == expected
        return elapsed

    def read_frame(self, w, h):
        x, y, *p = struct.unpack('<8I', self.cpu.mem_read(PLANES, 32))
        assert (x, y) == (w, h)
        out = bytearray()
        for i, scale in enumerate((1, 2, 2)):
            stride = p[i+3]
            assert w//scale <= stride < 4096
            data = self.cpu.mem_read(p[i], stride*(h//scale))
            for j in range(0, len(data), stride):
                out += data[j:j+w//scale]
        return bytes(out)


def check_restart(opt):
    cpu = FFmpeg(opt.elf)
    w, h = 800, 480
    assert cpu.call('decoder_open') == 0
    cpu.cpu.mem_write(DATA, bytes(128))
    bad = cpu.call('decoder_step', DATA, 32, PLANES)
    assert bad & (1 << 31), hex(bad)
    assert cpu.call('decoder_close') == 0
    assert cpu.call('decoder_open') == 0
    packet = fixture(w, h, 'baseline', 30, 1500)[0][0]
    cpu.cpu.mem_write(DATA, packet + bytes(64))
    assert cpu.call('decoder_step', DATA, len(packet), PLANES) == 0
    ref = planar_bytes(decoder().decode(av.Packet(packet))[0])
    assert cpu.read_frame(w, h) == ref
    cpu.pack_frame(w, h, ref)
    # An invalid input must revoke the previous output even before libavcodec.
    for size in (0, 512 * 1024 + 1, 32):
        cpu.cpu.mem_write(DATA, bytes(128))
        assert cpu.call('decoder_step', DATA, size, PLANES) & (1 << 31)
        assert cpu.call('decoder_pack', 0xb00000, w*h*2, 2*w) == 0, size
        assert cpu.call('decoder_close') == 0
        assert cpu.call('decoder_open') == 0
        cpu.cpu.mem_write(DATA, packet + bytes(64))
        assert cpu.call('decoder_step', DATA, len(packet), PLANES) == 0
        assert cpu.read_frame(w, h) == ref
    assert cpu.call('decoder_close') == 0
    print(json.dumps(dict(invalid_packet=hex(bad), restart_frame=sha256(ref).hexdigest(), residual=0)))


def compare(opt, w, h, profile):
    packets, level = fixture(w, h, profile, 30, 1500)
    ref = decoder()
    frames = [planar_bytes(f) for p in packets for f in ref.decode(av.Packet(p))]
    assert not ref.decode(None) and len(frames) == len(set(frames)) == 4
    out = dict(size=[w, h], profile=profile, level=level,
               encoded=sha256(b''.join(packets)).hexdigest(), i420=sha256(b''.join(frames)).hexdigest())
    for lib in (['ff', 'bsd'] if profile == 'baseline' else ['ff']):
        slots = neon = 0
        def count(cpu, addr, size, data):
            nonlocal slots, neon
            slots += 1
            if addr in kernels:
                neon += 1
        times, peaks, residual = [], [], []
        if lib == 'ff':
            ff = FFmpeg(opt.elf)
            kernels = {v for k, v in ff.address.items() if 'neon' in k.lower()}
            cpu = ff.cpu
        else:
            probe = TimedProbe(opt.build, 'software-selected', w, h)
            cpu = probe.cpu
            kernels = set()
        if opt.count:
            cpu.hook_add(UC_HOOK_CODE, count)
        for session in range(1 if opt.count else 2):
            if lib == 'ff':
                assert ff.call('decoder_open') == 0
            else:
                handle = probe.open_decoder()
                assert handle
            for index, packet in enumerate(packets):
                if lib == 'ff':
                    cpu.mem_write(DATA, packet + bytes(64))
                    t = perf_counter()
                    rc = ff.call('decoder_step', DATA, len(packet), PLANES)
                    times.append(round((perf_counter()-t)*1000, 3))
                    assert rc == 0, hex(rc)
                    assert ff.read_frame(w, h) == frames[index]
                    if not opt.count:
                        out.setdefault('uyvy_ms', []).append(ff.pack_frame(w, h, frames[index]))
                    peaks.append(ff.call('heap_used'))
                else:
                    t = perf_counter()
                    assert probe.send(handle, packet) == 1
                    times.append(round((probe.arrived-t)*1000, 3))
                    assert probe.outputs[-1] == frames[index]
                    peaks.append(sum(probe.allocations.values()))
            if lib == 'ff':
                residual.append(ff.call('decoder_close'))
            else:
                probe.call('i30_video_close', handle)
                residual.append(sum(probe.allocations.values()))
                assert not probe.open_attempts
        assert len(set(residual)) == 1
        out[lib] = dict(after_frame_max=max(peaks), residual=residual, wall_ms=times,
                        instruction_hooks=slots, neon_entries=neon)
    print(json.dumps(out), flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('elf', type=Path)
    ap.add_argument('build', type=Path)
    ap.add_argument('--rom-exports', type=Path, required=True)
    ap.add_argument('--count', action='store_true')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--restart', action='store_true')
    args = ap.parse_args()
    if not __debug__:
        ap.error('Assertions must be enabled')
    ce.FORMAT = args.rom_exports
    if args.restart:
        check_restart(args)
        raise SystemExit(0)
    for profile in (('baseline', 'main', 'high') if args.all else ('baseline',)):
        for size in (SIZES if args.all else [(800, 480)]):
            compare(args, *size, profile)
