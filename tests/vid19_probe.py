"""OASIS tagged 800x480 AVC controls. No driver IO or phone payloads."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from struct import pack, unpack_from
import subprocess
from tempfile import TemporaryDirectory

import av
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP
from ce_level16 import ROOT, align, decoder, inspect, nal, planar_bytes, seed, ue
from verify_dsp_h264_vectors import pack_uyvy


def au(tag, n):
    if not 0 <= n < 60 or not 0 <= tag < 64:
        raise ValueError('tag or frame out of range')
    # Unfiltered PCM at the lower right in the IDR, then one new block per P.
    # The rest of each P must come from its predecessor.
    q = (tag+n) % 64
    pcm = bytes([32+q])*256 + bytes([64+q])*64 + bytes([160+q])*64
    if not n:
        header = ue(0)+ue(2)+ue(0)+'0000'+ue(0)+'00'+ue(0)+ue(1)
        bits = header+(ue(3)+ue(0)+ue(0)+'1')*1499+ue(25)
        return seed()[0]+nal(0x65,align(bits)+pcm+b'\x80')
    mb = (101*n) % 1499
    hdr = ue(0)*3 + format(n % 16,'04b')+'000'+ue(0)+ue(1)
    return nal(0x41,align(hdr+ue(mb)+ue(30))+pcm+align(ue(1499-mb)+'1'))


def arm():
    cc = Path(os.environ['GD13MY_HOME_CC'])
    with TemporaryDirectory() as tmp:
        elf = Path(tmp)/'probe.elf'
        subprocess.run([cc,'-Os','-marm','-march=armv4t','-mfloat-abi=soft','-ffreestanding',
                        '-nostdlib','-Wl,-Ttext=0x10000,-e,oasis_vid19_pixels',
                        ROOT/'src/ce/experiments/oasis_vid19_probe.c','-lc','-lgcc','-o',elf],check=True)
        entry = unpack_from('<I',elf.read_bytes(),24)[0]
        raw = elf.with_suffix('.bin')
        subprocess.run([cc.with_name('arm-none-eabi-objcopy.exe'),'-O','binary',elf,raw],check=True)
        code = raw.read_bytes()
    cpu = Uc(UC_ARCH_ARM,UC_MODE_ARM)
    cpu.mem_map(0x10000,0x200000)
    cpu.mem_write(0x10000,code)

    def check(pixels,tag,n,stride=1600,short=0):
        cpu.mem_write(0x40000,bytes(pixels))
        cpu.mem_write(0x30000,pack('<I',n))
        cpu.reg_write(UC_ARM_REG_SP,0x30000)
        cpu.reg_write(UC_ARM_REG_LR,0x20000)
        for i,v in enumerate((0x40000,len(pixels)-short,stride,tag)):
            cpu.reg_write(UC_ARM_REG_R0+i,v)
        cpu.emu_start(entry,0x20000,count=8000000)
        assert cpu.reg_read(UC_ARM_REG_PC)==0x20000
        return cpu.reg_read(UC_ARM_REG_R0)
    return check,sha256(code).hexdigest()


def trial(path=None):
    if not __debug__:
        raise RuntimeError('assertions required')
    check,digest = arm()
    host = decoder()
    baseline = inspect(b''.join(seed()))
    stream = bytearray()
    first = previous = None
    for tag in (7,42):
        for n in range(60):
            data = au(tag,n)
            if not n:
                assert inspect(data) == baseline
            stream.extend(data)
            frame, = host.decode(av.Packet(data))
            assert not frame.is_corrupt and frame.pict_type == (2 if n else 1)
            pixels = pack_uyvy(planar_bytes(frame),800,480)
            assert check(pixels,tag,n)==0,(tag,n)
            if not n:
                if first is not None:
                    assert check(first,tag,0)==1500
                first = pixels
            if n == 1:
                assert check(previous,tag,n)==102
                assert check(pixels,tag,n,short=1)==0xffffffff
                assert check(pixels,tag,n,0xffffffff)==0xffffffff
                swapped = pixels.copy()
                swapped[::4],swapped[2::4] = pixels[2::4],pixels[::4]
                assert check(swapped,tag,n)==102
                torn = pixels.copy()
                torn[-1] ^= 1
                assert check(torn,tag,n)==1500
                padded = b''.join(pixels[i:i+1600]+b'\xcc'*32 for i in range(0,len(pixels),1600))
                assert check(padded,tag,n,1632)==0
            previous = pixels
    assert not host.decode(None)
    if path:
        with path.open('xb') as f:
            f.write(stream)
    return dict(arm_sha256=digest,annex_b_sha256=sha256(stream).hexdigest(),
                scope='Host AVC decode and ARM immutable UYVY comparison only',
                gops=2,frames=120,negative_cases=11,padded_cases=2,sps=baseline['sps'])


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--write-annex-b',type=Path)
    print(json.dumps(trial(cli.parse_args().write_annex_b),indent=2))
