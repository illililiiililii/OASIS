"""Isolated CE h264bsd output to guarded UYVY memory. No display or DSP emulation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import subprocess
from tempfile import TemporaryDirectory

import av
from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_BLOCK
from unicorn.arm_const import (UC_CPU_ARM_CORTEX_A8, UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC,
                              UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_PC, UC_ARM_REG_LR)
import emulate_ce_usb
from verify_ce_vid1_matrix import StreamProbe, fixture, decoder, planar_bytes, SIZES


class Packer:
    def __init__(self, cc, paired):
        with TemporaryDirectory() as temp:
            out = Path(temp) / 'pack.elf'
            subprocess.run([cc, '-O2', '-mcpu=cortex-a8', '-mfpu=neon', '-mfloat-abi=softfp',
                            '-marm', '-nostdlib', '-Wl,-Ttext=0x10000,-e,i30_neon_pack_uyvy',
                            *(['-DI30_PAIR_UYVY_TRIAL'] if paired else []),
                            Path(__file__).resolve().parents[1] / 'src/ce/ce_aa_uyvy_neon.c', '-lgcc', '-o', out], check=True)
            with out.open('rb') as src:
                elf = ELFFile(src)
                self.entry = elf.header.e_entry
                code = elf.get_section_by_name('.text').data()
        self.cpu = cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
        cpu.mem_map(0x10000, 0x400000)
        cpu.mem_write(0x10000, code)
        cpu.reg_write(UC_ARM_REG_C1_C0_2, 0xf00000)
        cpu.reg_write(UC_ARM_REG_FPEXC, 1 << 30)
        cpu.hook_add(UC_HOOK_BLOCK, self.block)

    def block(self, cpu, address, size, user):
        self.slots += size // 4

    def run(self, data, geometry, short=False):
        w, h, left, top, width, height = geometry
        pitch = 2 * width + 32
        size = pitch * (height - 1) + 2 * width
        assert len(data) == w * h * 3 // 2
        cpu = self.cpu
        cpu.mem_write(0x30000, pack('<6I', *geometry))
        cpu.mem_write(0x100000, data)
        guard = b'\xa5' * (size + 64)
        cpu.mem_write(0x200000, guard)
        cpu.mem_write(0x90000, pack('<I', pitch))
        cpu.reg_write(UC_ARM_REG_SP, 0x90000)
        cpu.reg_write(UC_ARM_REG_LR, 0x20000)
        for index, value in enumerate((0x30000, 0x100000, 0x200020, size - short)):
            cpu.reg_write(UC_ARM_REG_R0 + index, value)
        self.slots = 0
        cpu.emu_start(self.entry, 0x20000, timeout=8000000)
        assert cpu.reg_read(UC_ARM_REG_PC) == 0x20000
        assert cpu.reg_read(UC_ARM_REG_R0) == int(not short)
        ref = bytearray(guard)
        if not short:
            for row in range(height):
                start = 32 + row * pitch
                y = (top + row) * w + left
                u = w * h + ((top + row) // 2) * (w // 2) + left // 2
                v = u + w * h // 4
                end = start + 2 * width
                ref[start:end:4] = data[u:u+width//2]
                ref[start+2:end:4] = data[v:v+width//2]
                ref[start+1:end:2] = data[y:y+width]
        assert cpu.mem_read(0x200000, len(ref)) == ref
        return self.slots


def verify(build, packers, w, h):
    packets, level = fixture(w, h, 'baseline', 30, 1500)
    dec = decoder()
    reference = [planar_bytes(f) for p in packets for f in dec.decode(av.Packet(p))]
    assert not dec.decode(None) and len(set(reference)) == 4
    probe = StreamProbe(build, 'software-selected', w, h)
    totals = [0, 0]
    for session in range(2):
        handle = probe.open_decoder()
        assert handle
        for packet in packets:
            assert probe.send(handle, packet) == 1
        probe.call('i30_video_close', handle)
        assert not (probe.allocations or probe.buffers or probe.claim_open or probe.device_open or probe.open_attempts)
        assert probe.outputs == reference
        if not session:
            for index, packer in enumerate(packers):
                for frame in probe.outputs:
                    totals[index] += packer.run(frame, (w, h, 0, 0, w, h))
                packer.run(reference[0], (w, h, 0, 0, w, h), short=True)
                packer.run(reference[1], (w, h, 2, 1, w-6, h-3))
        probe.outputs.clear()
    return dict(size=[w, h], level=level, input=sha256(b''.join(packets)).hexdigest(),
                i420=sha256(b''.join(reference)).hexdigest(), slots=totals)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('--compiler', required=True)
    parser.add_argument('--rom-exports', type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        parser.error('Requires assertions')
    emulate_ce_usb.FORMAT = args.rom_exports
    variants = [Packer(args.compiler, paired) for paired in (False, True)]
    for size in SIZES:
        print(json.dumps(verify(args.build, variants, *size)), flush=True)
