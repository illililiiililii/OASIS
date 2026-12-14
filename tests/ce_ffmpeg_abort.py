"""Cut off a dependent AU in an authenticated session. No images or devices."""
import argparse
import json
from pathlib import Path
from hashlib import sha256
import ssl
import struct

from measure_ce_ffmpeg import API, Trial, Overlay, load_pe, ce, reference, test_identity


def exercise(build, path, provider, identity, peer, index, half):
    frames = [f for f,_ in ce.stress_frames(30,12,motion=True)]
    refs = reference(frames)
    frames[index] = frames[index][:len(frames[index])//2] if half else bytes(32)
    dll = build/'i30usb.dll'
    g = Trial(dll,dict(identity,**{'i30-aa-accel.opt':b'D'}),peer,frames,False,False)
    g.mode, g.hashes, g.cpu_frames = 'ff', [], []
    g.overlay = Overlay(provider,build)
    g.on_frame = g.finish_frame
    entry = load_pe(g,path,0x35000000)
    g.attach()
    entry(0)
    peak,left,decoded,packed,owner,au = struct.unpack('<6I',g.cpu.mem_read(API+24,24))
    print(json.dumps(dict(cut=index,half=half,wrong=sum(a!=b[1] for a,b in zip(g.overlay.hashes,refs)),acks=g.video_acks,painted=g.projected,decoded=decoded,packed=packed,
                          peak=peak,left=left,owner=owner,allocs=len(g.allocations),
                          surfaces=len(g.overlay.t.objects),bsd=g.stats['h264bsdDecode_calls'],
                          input_copy=au,graceful=g.closed_gracefully)))
    assert not g.closed_gracefully
    assert g.authenticated and not g.allocations and not g.handles and not g.overlay.t.objects
    assert not owner and not left and not g.stats['h264bsdDecode_calls']
    assert g.video_acks == g.projected == decoded == packed == index
    assert g.overlay.hashes == [r[1] for r in refs[:index]]
    assert au == sum(map(len,frames[:index+1]))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('build','decoder','provider','rom','openssl'):
        p.add_argument(k,type=Path)
    args = p.parse_args()
    if not __debug__:
        p.error('requires assertions')
    ce.FORMAT = args.rom
    with test_identity(args.openssl) as (cert,key,peer):
        pem = cert.read_bytes()
        pin = sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
        identity = {'i30-aare.opt':b'1\n','i30-aare-ca.pem':pem,'i30-aare-client.pem':pem,
                    'i30-aare-client-key.pem':key.read_bytes(),'i30-aare-peer-sha256.txt':pin+b'\r\n'}
        for index in (1,5,11):
            for half in (True, False):
                exercise(args.build,args.decoder,args.provider,identity,peer,index,half)
