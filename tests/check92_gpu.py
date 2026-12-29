"""Compare local hardware decoders against the I420 software reference, with CPU readback."""
import av
from hashlib import sha256
import json
from statistics import median
from time import perf_counter_ns, process_time_ns

from i30_receiver.video import H264Decoder
from sps15 import packets
from verify_ce_vid1_matrix import planar_bytes


def run(backend, aus, reference=None):
    started, cpu = perf_counter_ns(), process_time_ns()
    dec = H264Decoder(av,backend)
    hardware = dec.codec.is_hwaccel
    elapsed, hashes = [], []
    for i,payload in enumerate(aus):
        before = perf_counter_ns()
        packet = av.Packet(payload)
        packet.is_keyframe = i % 30 == 0
        frames = list(dec.check_frames(dec.decode_packet(packet)))
        if len(frames) != 1:
            raise ValueError('not synchronous')
        f, = frames
        if (f.width,f.height) != (800,480):
            raise ValueError('geometry')
        yuv = planar_bytes(f.reformat(format='yuv420p'))
        assert len(yuv) == 576000
        elapsed.append((perf_counter_ns()-before)/1e6)
        hashes.append(sha256(yuv).hexdigest())
    assert not dec.codec.decode(None)
    return hashes,dict(backend=backend, frames=len(hashes), hardware=hardware, fallback=dec.fallback,
                       wall_ms=round((perf_counter_ns()-started)/1e6,3),
                       cpu_ms=round((process_time_ns()-cpu)/1e6,3),
                       median_ms=round(median(elapsed),4), max_ms=round(max(elapsed),4),
                       mismatches=sum(a!=b for a,b in zip(hashes,reference,strict=True)) if reference else 0)


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    source = list(packets(31,30,90))
    assert len(source) == 90
    digest = sha256(b''.join(source)).hexdigest()
    hashes,sw = run('software',source)
    reports = [sw]
    for backend in ('d3d11va','dxva2'):
        try:
            _,result = run(backend,source,hashes)
        except (ValueError, av.FFmpegError, OSError) as exc:
            result = dict(backend=backend,error=type(exc).__name__)
        reports.append(result)
    print(json.dumps(dict(input=digest, pyav=av.__version__, backends=reports),indent=2))
