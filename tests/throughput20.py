"""OASIS ARM end-to-end timing with real scalar PE, isolated AAP peer and DD doubles."""
from verify_ff10 import (WORK, ce, reference, test_identity, Path, os, sha256, ssl,
                         Native, Surface, DD, scalar, BASE)
from time import monotonic, process_time
import json
import gc


def measure(name, peer, files, frames, refs):
    folder = WORK / 'oasis17' / name / 'planar/isolated-field-diagnostic-batch'
    guest = Native(folder/'i30usb.dll', files, peer, frames, False, False)
    if name == 'large20':
        guest.max_read = 8192
    guest.mode, guest.hashes, guest.cpu_frames = 'planar', [], []
    guest.overlay = Surface(DD, folder)
    scalar(guest.overlay.t.cpu)
    guest.on_frame = guest.finish_frame
    guest.mount()
    t, c = monotonic(), process_time()
    guest.attach()
    cpu, wall = process_time()-c, monotonic()-t
    assert guest.run(guest.entry, (BASE,0,0)) == 1
    assert guest.authenticated and guest.closed_gracefully and guest.input_bound
    assert guest.video_acks == guest.projected == len(frames)
    assert len(guest.frame_times) == len(guest.cpu_frames) == len(frames)
    assert [x[:3] for x in guest.touch_reports] == list(guest.gesture)
    assert guest.hashes == [r[0] for r in refs]
    assert guest.overlay.hashes == [r[1] for r in refs]
    assert 'FF10: first 800x480' in guest.debug and 'FF10: DD accepted I420' in guest.debug
    assert not (guest.allocations or guest.loaded or guest.transfers or guest.pipes or guest.overlay.t.objects)
    result = dict(name=name, dll=sha256((folder/'i30usb.dll').read_bytes()).hexdigest(),
                  peak=guest.peak_bytes, requests=sum(guest.video_reads.values()),
                  active_s=round(wall,4), cpu_s=round(cpu,4), ack_count=guest.video_acks,
                  avg_ms=round(sum(guest.frame_times)/len(frames),3),
                  ack_hz=round(1000*len(frames)/sum(guest.frame_times),4),
                  frame_cpu_ms=round(sum(guest.cpu_frames)/len(frames)/1e6,3))
    return result


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
    frames=[p for p,_ in ce.stress_frames(30,36,motion=True)]
    refs=reference(frames)
    print(json.dumps(dict(stream=sha256(b''.join(frames)).hexdigest(),lengths=list(map(len,frames)))),flush=True)
    with test_identity(Path('C:/Program Files/Git/mingw64/bin/openssl.exe')) as (cert,key,peer):
        pem=cert.read_bytes()
        pin=sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
        files={'i30-aare.opt':b'1\n','i30-aare-ca.pem':pem,'i30-aare-client.pem':pem,
               'i30-aare-client-key.pem':key.read_bytes(),'i30-aare-peer-sha256.txt':pin+b'\r\n',
               'i30-aa-accel.opt':b'D'}
        for group in range(3):
            names=['fixed19','small19','large20']
            for name in names[group:]+names[:group]:
                gc.collect()
                print(json.dumps(measure(name,peer,files,frames,refs)),flush=True)
