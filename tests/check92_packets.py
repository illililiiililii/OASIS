"""Identify the synthetic encoder variability without starting a phone or CE."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path

import av

FOLDER = Path(__file__).resolve().parents[2]/'Workspace/astra62'


THREADS = 7
ORIGINAL = '4a7e47f7327f59f9f7b37770872892566b0efff3a4137bbf1401c12bad096c3a'


def pin(peer):
    if peer.encoder is None or peer.encoder.is_open:
        raise ValueError('set slice count before encoding')
    peer.encoder.thread_count = THREADS


def confirm(rows):
    digests = [bytes.fromhex(s) for _,s in rows]
    if len(digests) != 42 or any(len(s)!=32 for s in digests) or sha256(b''.join(digests)).hexdigest()!=ORIGINAL:
        raise ValueError('synthetic H.264 input changed from mtls89p901')


def encoded_packets(threads=0):
    ctx = av.CodecContext.create('libx264','w')
    ctx.width, ctx.height = 800,480
    ctx.pix_fmt = 'yuv420p'
    ctx.time_base = Fraction(1,30)
    ctx.options = dict(preset='ultrafast', tune='zerolatency', profile='baseline', g='30', sc_threshold='0')
    ctx.thread_count = threads
    for i in range(42):
        pic = av.VideoFrame(800,480,'yuv420p')
        for plane,colour in zip(pic.planes,(81,90,240),strict=True):
            plane.update(bytes([colour])*plane.buffer_size)
        for y in range(16,48):
            p = y*pic.planes[0].line_size + (i*11)%736
            memoryview(pic.planes[0])[p:p+64] = b'\xeb'*64
        pic.pts = i
        encoded = b''.join(bytes(packet) for packet in ctx.encode(pic))
        assert encoded
        yield encoded
    assert not ctx.encode(None)


def packets(threads=0):
    for encoded in encoded_packets(threads):
        yield len(encoded),sha256(encoded).hexdigest()


def original(tag):
    r = json.loads((FOLDER/tag/'closed89.json').read_bytes())
    return [(x['bytes'],x['h264_sha256']) for x in r['ack']]


def check():
    baseline, gap = [original(t) for t in ('mtls89p901','mtls89p92videoPendingGap1')]
    confirm(baseline)
    assert list(packets(4)) == gap
    assert all(a!=b for a,b in zip(gap,baseline,strict=True))
    try:
        confirm(gap)
    except ValueError:
        pass
    else:
        raise AssertionError('unexpected acceptance')
    pinned = list(packets(THREADS))
    confirm(pinned)
    assert pinned == baseline
    print('auto bytes', next(packets())[0], 'fixed bytes', pinned[0][0], 'matched', len(pinned))


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('checks required')
    check()
