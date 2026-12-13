"""Check linked RC3 packers from actual H.264 packets to a guarded COM double.

The ARM software path decodes the stream. In the VID1 test only, FFmpeg
substitutes for the missing DSP. No timings here represent a physical LCD.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
from time import perf_counter

import av
import pefile
from unicorn.arm_const import UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC

import emulate_ce_usb
from verify_ce_ddraw_output import DirectDraw, GEOMETRY, WINDOW
from verify_ce_vid1_matrix import StreamProbe, decoder, fixture, planar_bytes, uyvy_bytes

W, H = 800, 480
SOURCE, SURFACE, NAV = 0x31000000, 0x31100000, 0x30000000


def duplicate_chroma(frame):
    """Convert I420 to UYVY with nearest row replication, as the provider does."""
    pixels = W * H
    out = bytearray(pixels * 2)
    out[1::2] = frame[:pixels]
    for row in range(H):
        start = row * 2 * W
        for lane, plane in ((0, pixels), (2, pixels * 5 // 4)):
            pos = plane + (row // 2) * W // 2
            out[start + lane:start + 2 * W:4] = frame[pos:pos + W // 2]
    return bytes(out)


def decode(build, packets, mode):
    probe = StreamProbe(build, mode, W, H)
    handle = probe.open_decoder()
    assert handle
    for packet in packets:
        assert probe.send(handle, packet) == 1
    probe.call('i30_video_close', handle)
    assert not (probe.allocations or probe.buffers or probe.claim_open or probe.device_open)
    assert probe.decodes == (len(packets) if mode == 'normal' else 0)
    return probe.outputs


def surfaces(provider, build, frames, expected, symbol):
    meta = json.loads((build / 'abi.json').read_bytes())['i30nav.dll']
    nav = (build / 'i30nav.dll').read_bytes()
    assert sha256(nav).hexdigest() == meta['sha256']
    code = pefile.PE(data=nav).get_memory_mapped_image(ImageBase=NAV)
    test = DirectDraw(provider)
    test.instruction_limit = 40_000_000
    test.timeout_us = 20_000_000
    cpu = test.cpu
    cpu.mem_map(NAV, (len(code) + 4095) & ~4095)
    cpu.mem_write(NAV, code)
    if symbol == 'neon_uyvy_rva':
        cpu.reg_write(UC_ARM_REG_C1_C0_2, 0x00f00000)
        cpu.reg_write(UC_ARM_REG_FPEXC, 1 << 30)
    cpu.mem_map(SOURCE, 2 * 1024 * 1024)
    test.width, test.height, test.pitch = W, H, W * 2 + 16
    test.surface = SURFACE
    cpu.mem_write(GEOMETRY, pack('<6I', W, H, 0, 0, W, H))
    target = 'I30DdrawPresentStatus' if symbol else 'I30DdrawPresent'
    args = (WINDOW, GEOMETRY, SOURCE, test.safety, 0)
    if symbol:
        args += (NAV + meta[symbol],)
    times = []
    assert len(frames) == len(expected) == 4
    for frame, answer in zip(frames, expected):
        cpu.mem_write(SOURCE, frame)
        cpu.mem_write(SURFACE - 16, b'\xa5' * (test.pitch * H + 32))
        start = perf_counter()
        result = test.run(test.exports[target], args)
        times.append(round(1000 * (perf_counter() - start), 3))
        assert result == 1 and cpu.mem_read(SOURCE, len(frame)) == frame
        guard = b'\xa5' * 16
        rows = [answer[y:y + W * 2] for y in range(0, len(answer), W * 2)]
        assert cpu.mem_read(SURFACE - 16, test.pitch * H + 32) == guard + guard.join(rows) + guard * 2
    test.preempt = True
    assert test.run(test.exports[target], args) != 1
    assert not test.objects
    test.preempt = False
    test.safe_to_present = True
    assert test.run(test.exports[target], args) == 1
    test.yield_output()
    return {'mock_present_wall_ms': times, 'sha256': sha256(b''.join(expected)).hexdigest(),
            'preempt_and_reopen': True}


def main(args):
    if not __debug__:
        raise RuntimeError('Assertions required')
    emulate_ce_usb.FORMAT = args.rom_exports.resolve(strict=True)
    packets, _ = fixture(W, H, 'baseline', 30, 1500)
    ref = decoder()
    frames = [frame for packet in packets for frame in ref.decode(av.Packet(packet))]
    frames.extend(ref.decode(None))
    software = decode(args.build, packets, 'software-selected')
    assert software == [planar_bytes(frame) for frame in frames]
    packed = decode(args.build, packets, 'normal')
    assert packed == [uyvy_bytes(frame) for frame in frames]
    expected = [duplicate_chroma(frame) for frame in software]
    result = {'provider': sha256(args.provider.read_bytes()).hexdigest(),
              'stream': sha256(b''.join(packets)).hexdigest(), 'physical_dsp': False}
    for name, symbol in (('scalar', None), ('neon', 'neon_uyvy_rva')):
        result[name] = surfaces(args.provider, args.build, software, expected, symbol)
    result['ffmpeg_vid1_double'] = surfaces(args.provider, args.build, packed, packed, 'packed_uyvy_rva')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('provider', type=Path)
    parser.add_argument('--rom-exports', type=Path, required=True)
    main(parser.parse_args())
