"""Trace unmodified .061 multimedia admission branches up to the next diagnostic or continuation."""
import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack

import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R6

from build_gd13my_diska import app_files


def verify(root):
    data = next(d for name, d in app_files((root / 'APP.hdr').read_bytes(), (root / 'APP.spd.000').read_bytes())
                if name.lower().endswith('/libmmcodec.dll'))
    assert sha256(data).hexdigest() == 'b152e2238304acd3aa2dae947a17872ec3cff7165995faa87f802d09543bbfc2'
    pe = pefile.PE(data=data)
    assert pe.OPTIONAL_HEADER.ImageBase == 0x100000
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x100000, 0x100000)
    cpu.mem_write(0x100000, pe.get_memory_mapped_image()[:0x100000])
    cpu.mem_map(0x300000, 4096)

    def branch(video, audio, width, height):
        cpu.reg_write(UC_ARM_REG_R6, 0x300000)
        cpu.mem_write(0x30000c, pack('<III', video, width, height))
        cpu.mem_write(0x300030, pack('<I', audio))
        pc = 0x106ea8
        for _ in range(48):
            if pc == 0x1070d4:
                return 'continue'
            if pc in (0x108708, 0x106fa0, 0x106edc):
                address = cpu.reg_read(UC_ARM_REG_R0)
                message = bytes(cpu.mem_read(address, 160)).decode('utf-16le', 'replace').split(chr(0))[0]
                label = {0x108708: 'H264(H263)', 0x106fa0: 'video Size', 0x106edc: 'WMA'}[pc]
                assert label + ' is not support' in message or label + ' Codec is not support' in message
                return label
            cpu.emu_start(pc, 0, count=1)
            pc = cpu.reg_read(UC_ARM_REG_PC)
        raise AssertionError(hex(pc))

    for codec in (6, 9, 17):
        for width, height in ((320, 240), (720, 480), (800, 480)):
            assert branch(codec, 1, width, height) == 'H264(H263)'
        assert branch(codec, 0x40, 320, 240) == 'WMA'
    for codec in range(10, 15):
        assert branch(codec, 1, 720, 480) == 'continue'
        for w, h in ((721, 480), (720, 481), (800, 480)):
            assert branch(codec, 1, w, h) == 'video Size'
    print('32 branch probes passed. Continuing past the size check does not imply playback.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    if not __debug__:
        parser.error('Assertions required')
    verify(parser.parse_args().root)
