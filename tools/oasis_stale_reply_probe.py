"""OASIS: off-target stale-pixel counterexample using the 01c74b2 ARM fixture.
Never use on a device. The IOCTL reply is deliberately synthetic, not a DSP result.
"""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--astra', type=Path, required=True)
p.add_argument('--build', type=Path, required=True)
a = p.parse_args()
# Reject changing helpers: the reproducer is tied to the reviewed baseline.
for name in ('verify_ce_vid1_video.py', 'emulate_ce_usb.py', 'gd13my_field_accel_log.py', 'verify_h264_neon_chroma.py'):
    path = 'tools/' + name
    expected = subprocess.check_output(['git', '-C', str(a.astra), 'show', '01c74b2:' + path])
    if (a.astra / path).read_bytes().replace(b'\r\n', b'\n') != expected.replace(b'\r\n', b'\n'):
        raise ValueError('Helper differs from 01c74b2: ' + path)
sys.path[:0] = [str(a.astra/'tools'), str(a.astra/'src')]
import av
import emulate_ce_usb
from verify_h264_neon_chroma import video_sample
from verify_ce_vid1_video import Vid1, DECODE, OUTPUT

class NoPixelCompletion(Vid1):
    def DeviceIoControl(self, handle, command, request, size, output, out_size, actual):
        if command != DECODE:
            return super().DeviceIoControl(handle, command, request, size, output, out_size, actual)
        old = bytes(self.cpu.mem_read(OUTPUT, self.width*self.height*2))
        result = super().DeviceIoControl(handle, command, request, size, output, out_size, actual)
        self.cpu.mem_write(OUTPUT, old)  # emulate success metadata without a pixel update
        return result
    def packed(self, context, geometry, data, *_):
        self.shown.append(hashlib.sha256(self.cpu.mem_read(data, self.width*self.height*2)).hexdigest())
        self.hardware_frames += 1
        return 1

emulate_ce_usb.FORMAT = Path('D:/GD13MY-Dev-Interim/Tools/phase1-rom.json').resolve(strict=True)
codec = av.CodecContext.create('h264','r')
stream = video_sample(320,240,4,motion=True)
packets = [bytes(x) for x in codec.parse(stream)+codec.parse()]
input_hashes = [hashlib.sha256(packet).hexdigest() for packet in packets[:3]]
assert len(set(input_hashes)) == 3
test = NoPixelCompletion(a.build,'normal',320,240)
test.shown=[]
dec = test.open_decoder()
results = [test.send(dec, packet) for packet in packets[:3]]
test.call('i30_video_close', dec)
zero_hash=hashlib.sha256(bytes(320*240*2)).hexdigest()
assert results == [1,1,1] and test.shown == [zero_hash]*3
print(json.dumps({'kind':'synthetic_ARM_counterexample_not_real_DSP', 'build_sha256':hashlib.sha256((a.build/'i30usb.dll').read_bytes()).hexdigest(), 'submitted':3,'input_sha256':input_hashes,'return_values':results,'shown_sha256':test.shown,'net_output_update_by_double':False,'message':'Successful metadata without pixel writes was presented three times'},indent=2))
