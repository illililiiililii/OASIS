"""Exercise real x264 packets on the linked VID1 and software paths, without hardware."""

import argparse
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack

import av

import emulate_ce_usb
from verify_ce_vid1_video import ALLOC, CLEANUP, DECODE, FREE, INIT, INPUT, OUTPUT, Vid1


SIZES = ((320, 240), (352, 288), (640, 360), (720, 480), (800, 480))
PROFILES = {'baseline': 66, 'main': 77, 'high': 100}


def fixture(width, height, profile, fps, kbps):
    codec = av.CodecContext.create('libx264', 'w')
    codec.width, codec.height, codec.pix_fmt = width, height, 'yuv420p'
    codec.framerate, codec.time_base, codec.thread_count = fps, Fraction(1, fps), 1
    codec.bit_rate = kbps * 1000
    codec.options = {
        'preset': 'veryfast', 'profile': profile, 'tune': 'zerolatency',
        'x264-params': f'keyint=30:scenecut=0:bframes=0:ref=1:vbv-maxrate={kbps}:vbv-bufsize={kbps}',
    }
    packets = []
    for index in range(4):
        frame = av.VideoFrame(width, height, 'yuv420p')
        for component, plane in enumerate(frame.planes):
            block = bytearray(plane.buffer_size)
            # Moving luma and chroma boundaries, including different rows.
            row = bytes(32 + ((x // 24 + component * 3 + index) % 8) * 24
                        for x in range(plane.width))
            for y in range(plane.height):
                start = y * plane.line_size
                shift = ((y // 32) * 8 + index * 2) % plane.width
                block[start:start + plane.width] = row[shift:] + row[:shift]
            plane.update(block)
        frame.pts = index
        packets.extend(bytes(packet) for packet in codec.encode(frame))
    packets.extend(bytes(packet) for packet in codec.encode(None))
    assert len(packets) == 4
    units = re.split(rb'\x00\x00\x00?\x01', packets[0])
    sps = next(unit for unit in units if unit and unit[0] & 31 == 7)
    assert sps[1] == PROFILES[profile]
    assert {5, 7, 8} <= {unit[0] & 31 for unit in units if unit}
    return packets, sps[3]


def planar_bytes(frame):
    assert frame.format.name == 'yuv420p'
    planes = []
    for plane in frame.planes:
        raw = bytes(plane)
        planes.append(b''.join(raw[y:y + plane.width] for y in range(0, plane.height * plane.line_size,
                                                                      plane.line_size)))
    return b''.join(planes)


def uyvy_bytes(frame):
    # Independent FFmpeg conversion for a packed output fixture.
    plane = frame.reformat(format='uyvy422').planes[0]
    raw = bytes(plane)
    return b''.join(raw[y:y + frame.width * 2] for y in range(0, frame.height * plane.line_size, plane.line_size))


def decoder():
    codec = av.CodecContext.create('h264', 'r')
    codec.thread_count = 1
    return codec


class StreamProbe(Vid1):
    """CPU substitute at the DECODE boundary. No TI firmware executes."""
    def __init__(self, build, mode, width, height):
        super().__init__(build, mode, width, height)
        self.codec = decoder()
        self.outputs = []
        self.requests = []
        self.windows = []

    def DeviceIoControl(self, handle, command, request, size, output, out_size, actual):
        if command in (INIT, DECODE, CLEANUP):
            self.requests.append((command, bytes(self.cpu.mem_read(request, size))))
        result = super().DeviceIoControl(handle, command, request, size, output, out_size, actual)
        if command == DECODE:
            # The base class checks byte identity against the submitted packet.
            # Decode only the bytes read back from the ARM input mapping.
            packet = bytes(self.cpu.mem_read(INPUT, self.word(request + 0x28)))
            frame, = self.codec.decode(av.Packet(packet))
            assert (frame.width, frame.height) == (self.width, self.height)
            self.cpu.mem_write(OUTPUT, uyvy_bytes(frame))
        return result

    def packed(self, context, geometry, data, *_):
        assert context == 1 and data == OUTPUT
        assert unpack('<6I', self.cpu.mem_read(geometry, 24)) == (
            self.width, self.height, 0, 0, self.width, self.height)
        self.outputs.append(bytes(self.cpu.mem_read(data, self.width * self.height * 2)))
        return 1

    def planar(self, context, geometry, data, *_):
        assert context == 1 and data not in (INPUT, OUTPUT)
        w, h, x, y, visible_w, visible_h = unpack('<6I', self.cpu.mem_read(geometry, 24))
        assert (visible_w, visible_h) == (self.width, self.height)
        assert w >= x + visible_w and h >= y + visible_h
        self.windows.append((w, h, x, y, visible_w, visible_h))
        pixels = bytearray()
        for divisor in (1, 2, 2):
            stride = w // divisor
            for row in range(y // divisor, (y + visible_h) // divisor):
                pixels.extend(self.cpu.mem_read(data + row * stride + x // divisor, visible_w // divisor))
            data += stride * (h // divisor)
        self.outputs.append(bytes(pixels))
        return 1


def check_stream(build, size, profile, fps, kbps, vectors):
    width, height = size
    packets, level = fixture(width, height, profile, fps, kbps)
    reference = decoder()
    frames = [frame for packet in packets for frame in reference.decode(av.Packet(packet))]
    frames.extend(reference.decode(None))
    assert len(frames) == len(packets)
    yuv = [planar_bytes(frame) for frame in frames]
    assert len(set(yuv)) == len(frames)
    packed = [uyvy_bytes(frame) for frame in frames]
    result = dict(width=width, height=height, profile=profile, profile_idc=PROFILES[profile],
                  level_idc=level, fps=fps, target_kbps=kbps, bytes=list(map(len, packets)),
                  stream_sha256=sha256(b''.join(packets)).hexdigest(),
                  reference_i420_sha256=sha256(b''.join(yuv)).hexdigest())
    if vectors:
        folder = vectors / f'{width}x{height}-{profile}-{fps}-{kbps}'
        folder.mkdir()
        (folder / 'input.h264').write_bytes(b''.join(packets))
        (folder / 'reference.i420').write_bytes(b''.join(yuv))
        manifest = dict(result, frames=len(yuv), nominal_fps=fps, reference_decoder='FFmpeg via PyAV',
                        frames_i420_sha256=[sha256(frame).hexdigest() for frame in yuv])
        (folder / 'vector.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    # Uncropped baseline is eligible. All other paths must avoid VID1 entirely.
    use_vid = profile == 'baseline' and not (height % 16 or width % 16)
    for mode in (('normal', 'no-device') if use_vid else ('normal',)):
        probe = StreamProbe(build, mode, width, height)
        dec = probe.open_decoder()
        assert dec
        returns = []
        for packet in packets:
            value = probe.send(dec, packet)
            returns.append(value)
            if value == 0xffffffff:
                break
        probe.call('i30_video_close', dec)
        assert not (probe.allocations or probe.buffers or probe.claim_open or probe.device_open)
        calls = [ev for ev in probe.events if isinstance(ev, int)]
        row = dict(opens=probe.open_attempts, calls=calls, push=returns, output_frames=len(probe.outputs))
        if use_vid and mode == 'normal':
            assert calls == [ALLOC, ALLOC, INIT] + [DECODE] * len(packets) + [CLEANUP, FREE, FREE]
            assert probe.outputs == packed
            # Reopen the same module and confirm the IDR can run again after close.
            probe.codec = decoder()
            reopened = probe.open_decoder()
            assert reopened and probe.send(reopened, packets[0]) == 1
            probe.call('i30_video_close', reopened)
            assert not (probe.allocations or probe.buffers or probe.claim_open or probe.device_open)
            assert [ev for ev in probe.events if isinstance(ev, int)][len(calls):] == [
                ALLOC, ALLOC, INIT, DECODE, CLEANUP, FREE, FREE]
            assert probe.outputs.pop() == packed[0]
            row['reopen_idr_match'] = True
            row['matched'] = 'ffmpeg-uyvy-to-arm-callback'
            row['uyvy_sha256'] = sha256(b''.join(probe.outputs)).hexdigest()
        else:
            assert not calls and probe.open_attempts == int(mode == 'no-device')
            if profile == 'baseline':
                assert probe.outputs == yuv, (size, profile, mode, returns)
                row['matched'] = 'h264bsd-i420-to-ffmpeg'
                row['geometry'] = probe.windows[0]
            else:
                assert returns == [0xffffffff] and not probe.outputs
                row['matched'] = 'unsupported'
        result[mode] = row
    return result


def main():
    if not __debug__:
        raise RuntimeError('Run ARM checks with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('--vectors', type=Path, help='New directory for x264 inputs and software I420 references')
    parser.add_argument('--rom-exports', type=Path, default=emulate_ce_usb.FORMAT)
    args = parser.parse_args()
    emulate_ce_usb.FORMAT = args.rom_exports.resolve(strict=True)
    if args.vectors:
        args.vectors.mkdir()
    for size in SIZES:
        for profile in PROFILES:
            print(json.dumps(check_stream(args.build, size, profile, 30, 1500, args.vectors)), flush=True)
    print(json.dumps(check_stream(args.build, SIZES[0], 'baseline', 15, 384, args.vectors)), flush=True)


if __name__ == '__main__':
    main()
