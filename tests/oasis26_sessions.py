"""Repeat authenticated Attach with a single OASIS device DLL in Unicorn.
The host simulates fresh attach indications, not electrical AOA resets.
"""
import json
import os
import ssl
from pathlib import Path
from hashlib import sha256
from ce_reconnect_bt13 import Observed, ce, test_identity
from oasis26_package import LAB


def series(cert,key,peer):
    driver=LAB/'release-worker/i30usb.dll'
    assert sha256(driver.read_bytes()).hexdigest()=='3427397e1cca1be709939ccc09f3aebdd4a84da308404cfe8aea63003f9d5ed3'
    pem=cert.read_bytes()
    pin=sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
    files={'i30-aare-ca.pem':pem,'i30-aare-client.pem':pem,
           'i30-aare-client-key.pem':key.read_bytes(),'i30-aare-peer-sha256.txt':pin+b'\n',
           'i30-aa-accel.opt':b'S'}
    frames=[p for p,_ in ce.stress_frames(30,6,motion=True)]
    guest=Observed(driver,files,peer,frames,False,False)
    guest.events.update({31:'Version',32:'AuthFailed'})
    for index in range(12):
        if index:
            assert guest.exited and not guest.worker
            guest.reconnect(peer)
            # Drop only completed scheduler records. Do not clear guest objects.
            guest.resume=guest.ready=guest.task=None
            guest.exited=False
        guest.focus,guest.sent,guest.continuous=[],[],True
        guest.pixels=sha256()
        guest.attach()
        assert guest.authenticated and guest.closed_gracefully and guest.input_bound
        assert guest.focus==[(1,1),(1,0)] and guest.sent==list(range(6))
        assert guest.video_acks==guest.projected==len(frames)
        assert guest.exited and not (guest.pipes or guest.transfers or guest.allocations)
        assert all(r[2] for r in guest.handles.values())
        assert [r[:3] for r in guest.touch_reports]==list(guest.gesture)
        print(json.dumps(dict(cycle=index+1,acks=guest.video_acks,touch=len(guest.touch_reports),
                              events=len(guest.handles),peak=guest.peak_bytes,
                              pixels=guest.pixels.hexdigest())),flush=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Assertions required')
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
    with test_identity(Path('C:/Program Files/Git/mingw64/bin/openssl.exe')) as material:
        series(*material)
