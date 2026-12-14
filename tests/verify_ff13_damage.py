"""A real non-decodable Annex B AU after reference frames, through ARM PE and AAP."""
from verify_ff10 import (BASE, OUT, Native, Surface, DD, ce, reference, scalar,
                         test_identity, Path, os, sha256, ssl)


def damaged(mode, build, peer, files, frames, refs):
    sequence=list(frames)
    sequence[2]=b'\x00\x00\x00\x01\x41'
    guest=Native(build/'i30usb.dll',files,peer,sequence,False,False)
    guest.mode, guest.hashes, guest.cpu_frames=mode,[],[]
    guest.overlay=Surface(DD,build)
    scalar(guest.overlay.t.cpu)
    guest.on_frame=guest.finish_frame
    guest.mount()
    guest.attach()
    assert guest.run(guest.entry,(BASE,0,0))==1
    log=[s for s in guest.debug if s.startswith('FF10:')]
    print(mode,log,guest.video_acks,guest.projected,len(guest.allocations),guest.loaded)
    assert guest.authenticated and guest.video_acks==guest.projected==2
    assert guest.hashes==[a[int(mode=='ff')] for a in refs[:2]]
    assert guest.overlay.hashes==[a[1] for a in refs[:2]]
    assert 'FF10: lost reference' in log and log[-1]=='FF10: closed'
    assert not guest.loaded and not guest.task and not guest.allocations and not guest.overlay.t.objects
    assert guest.ff10_guard and guest.word(guest.ff10_guard)==0


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
    frames=[p for p,_ in ce.stress_frames(30,12,motion=True)]
    refs=reference(frames)
    with test_identity(Path('C:/Program Files/Git/mingw64/bin/openssl.exe')) as (cert,key,peer):
        pem=cert.read_bytes()
        pin=sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
        files={'i30-aare.opt':b'1\n','i30-aare-ca.pem':pem,'i30-aare-client.pem':pem,
               'i30-aare-client-key.pem':key.read_bytes(),'i30-aare-peer-sha256.txt':pin+b'\r\n',
               'i30-aa-accel.opt':b'D'}
        for mode,folder in [('planar','planar'),('ff','packed')]:
            damaged(mode,OUT/folder/'isolated-field-diagnostic-batch',peer,files,frames,refs)
