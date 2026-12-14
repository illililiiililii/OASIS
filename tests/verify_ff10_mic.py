from pathlib import Path
import sys, os, ssl
sys.path.insert(0,str(Path('tests').resolve()))
import verify_ff10 as t
from hashlib import sha256

t.ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
frames=[p for p,_ in t.ce.stress_frames(30,12,motion=True)]
refs=t.reference(frames)
class Mic(t.Native):
    def __init__(self,*args):
        super().__init__(*args)
        self.optional_channels.remove(4)
        self.bt_mic_format=mic_ready
        if mic_ready:
            self.optional_channels.append(5)

    def attach(self):
        super().attach()
        channels=[item.id for item in self.services.channels]
        assert channels==([3,1,2,5] if mic_ready else [3,1,2])
        assert self.playback_queries==0 and self.capture_queries==1
        assert not self.calls['waveOutOpen'] and self.calls['waveInOpen']==1
        print(channels, self.capture_queries, self.playback_queries)
t.Native=Mic
with t.test_identity(Path('C:/Program Files/Git/mingw64/bin/openssl.exe')) as (cert,key,peer):
    pem=cert.read_bytes()
    pin=sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
    files={'i30-aare.opt':b'1\n','i30-aare-ca.pem':pem,'i30-aare-client.pem':pem,
           'i30-aare-client-key.pem':key.read_bytes(),'i30-aare-peer-sha256.txt':pin+b'\r\n',
           'i30-aa-accel.opt':b'D'}
    for mic_ready in (True,False):
        t.run(t.OUT/'mic/isolated-field-diagnostic-batch','planar',peer,files,frames,refs)
