"""Ephemeral ARM TLS test, no phone or CE files. PYTHONPATH=src;tools;tests."""
import json
import os
from pathlib import Path
import ssl
import subprocess
import sys
from tempfile import TemporaryDirectory
from hashlib import sha256

from oasis32_linked import Mixed, ce


def exercise(dll, files, ctx, jump=0, expected=None, clock=None):
    class Guest(Mixed):
        reads = 0
        def GetSystemTimeAsFileTime(self, output, *args):
            self.reads += 1
            if self.reads == 2:
                self.clock += jump
            return super().GetSystemTimeAsFileTime(output, *args)

    frames = [f for f, _ in ce.stress_frames(30, 12, motion=True)]
    g = Guest(dll, files, ctx, frames, False, False)
    if clock is not None:
        g.clock = clock
    g.user_exit = True
    g.slot_count = 4
    g.music = b'\x20\x4e\xe0\xb1'*960
    g.guide = b'\x70\x17'*320
    g.attach()
    assert not any("SHA-256:" in line or "TLS handshake message" in line for line in g.debug)
    if expected:
        # The remote TLS endpoint can finish before the CE final UTC check.
        # AAP must remain closed in either case.
        assert g.authenticated == bool(jump) and g.services is None and not g.projected
        assert 'i30 CE Android Auto AUTH_COMPLETE sent.' not in g.debug
        assert any(expected in m for m in g.debug), g.debug[-6:]
    else:
        assert g.authenticated and g.replied and g.retired and g.reads == 2, g.debug[-8:]
        assert g.video_acks == g.projected == len(frames)
        assert [e[:3] for e in g.touch_reports] == list(g.gesture)
        assert g.accepted[0] == b'\xf8\x2a\xe8\x03'*960
    print(expected or 'authenticated, touch, mix and goodbye', jump, g.reads, flush=True)


def build_enrolled(tmp, deps, profile, integrated, a009=False, *, dev47=False, dev48=False, dev49=False, audio50=None):
    ce.FORMAT = Path(os.environ['GD13MY_HOME_EXPORTS'])
    subprocess.run([sys.executable, '-B', 'tools/build_ce_usb.py', '--compiler', os.environ['GD13MY_HOME_CC'],
                    '--rom-exports', ce.FORMAT, '--bearssl-source', deps/'bearssl-0.6',
                    '--h264-source', deps/'h264bsd', '--device-identity', profile,
                    *'--device-build --runtime-acceleration --night-sensor --audio-playback --audio-capture --aoa-manufacturer Hyundai --directdraw-output --neon-bgra-opt-in --video-worker --usb-guidance --playback-four --join-20 --bounded-exit'.split(),
                    *('--ordered-return --pair-multiblock --media-burst --pcm-window --contact-release '
                      '--media-rejoin --prompt-gap'.split() if integrated else ['--return-probe']), *(['--a009'] if a009 else []), *(['--dev49'] if dev49 else ['--dev48'] if dev48 else ['--dev47'] if dev47 else []), *(['--audio50',audio50] if audio50 else []), tmp/'trial'],
                   stdout=subprocess.DEVNULL, check=True)
    dll = tmp/('trial-dev49-worker' if dev49 else 'trial-dev48-worker' if dev48 else 'trial-dev47-worker' if dev47 else 'trial-worker')/'i30usb.dll'
    if audio50:
        return tmp/('trial-audio50-'+audio50+'-dev49-worker')/'i30usb.dll'
    return dll


def run(tmp, deps, integrated=False):
    def openssl(*args):
        return subprocess.run(['C:/Program Files/Git/usr/bin/openssl.exe', *args], cwd=tmp,
                              capture_output=True, check=True).stdout

    def pem(name):
        return (tmp/(name+'.pem')).read_bytes()

    def digest(name):
        return sha256(ssl.PEM_cert_to_DER_cert(pem(name).decode())).hexdigest()

    openssl('req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2',
            '-subj', '/CN=local-ca', '-addext', 'basicConstraints=critical,CA:TRUE',
            '-out', 'ca.pem', '-keyout', 'ca.key')
    for name in ('client', 'peer', 'replacement'):
        openssl('req', '-new', '-newkey', 'rsa:2048', '-nodes', '-subj', '/CN='+name,
                '-out', name+'.csr', '-keyout', name+'.key')
        openssl('x509', '-req', '-in', name+'.csr', '-CA', 'ca.pem', '-CAkey', 'ca.key',
                '-CAcreateserial', '-days', '1' if name == 'peer' else '2', '-out', name+'.pem')
    profile = tmp/'public.json'
    profile.write_text(json.dumps({n:digest(n) for n in ('client','ca','peer')}))
    dll = build_enrolled(tmp, deps, profile, integrated)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ctx.maximum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(tmp/'peer.pem', tmp/'peer.key')
    ctx.load_verify_locations(cafile=str(tmp/'ca.pem'))
    ctx.verify_mode = ssl.CERT_REQUIRED
    files = {'i30-aare-ca.pem':pem('ca'), 'i30-aare-client.pem':pem('client'),
             'i30-aare-client-key.pem':(tmp/'client.key').read_bytes(),
             'i30-aare-peer-sha256.txt':digest('peer').encode()}
    for tag in ("received phone leaf SHA-256", "expected phone leaf SHA-256", "loaded leaf SHA-256"):
        assert tag.encode("utf-16le") not in dll.read_bytes()
    exercise(dll, files, ctx)
    # Realistic rotation with an unchanged CA and enrollment file. A second
    # valid cert must still fail until it has been independently enrolled.
    ctx.load_cert_chain(tmp/'replacement.pem', tmp/'replacement.key')
    exercise(dll, files, ctx, expected="phone certificate fingerprint does not match")
    ctx.load_cert_chain(tmp/'peer.pem', tmp/'peer.key')
    # Only the phone leaf expires between BearSSL and AUTH_COMPLETE. Both
    # samples stay inside normal RTC drift and client/CA validity.
    end = openssl('x509', '-in', 'peer.pem', '-enddate', '-noout').decode('ascii').strip()
    expiry = ssl.cert_time_to_seconds(end.split('=',1)[1])
    exercise(dll, files, ctx, 1, clock=expiry-1)
    exercise(dll, files, ctx, 2, 'UTC changed or expired', clock=expiry-1)
    for name, value, msg in [('client.pem',pem('peer'),'enrollment mismatch'),
                             ('peer-sha256.txt',digest('client').encode(),'enrollment mismatch'),
                             ('ca.pem',pem('client'),'trust anchor mismatch')]:
        exercise(dll, files | {'i30-aare-'+name:value}, ctx, expected=msg)
    for jump in (-1,3600,86401):
        exercise(dll, files, ctx, jump, 'UTC changed or expired')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('requires assertions')
    with TemporaryDirectory(prefix='oasis35-') as folder:
        if sys.argv[2:] not in ([], ['--gap40']):
            raise ValueError('expected dependency directory and optional --gap40')
        run(Path(folder), Path(sys.argv[1]), bool(sys.argv[2:]))
