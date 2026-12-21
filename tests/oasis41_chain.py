"""Device ARM test with short-lived offline certificates. No physical device."""
from hashlib import sha256
import json
from pathlib import Path
import ssl
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from oasis35_identity import build_enrolled, Mixed, ce
from oasis40_package import WORKER, NEW, DRIVER


class Timed(Mixed):
    config = hello = complete_tick = None
    session_size = 0
    clock_reads = 0
    unset = jump = 0

    def LocalAlloc(self, flags, size, *args):
        if flags == 64 and size > 100000:
            self.config = perf_counter_ns()
            self.session_size = size
        return super().LocalAlloc(flags, size, *args)

    def dispatch_frame(self, channel, flags, payload):
        if not channel and not flags & 8:
            if payload[:2] == b'\0\3' and self.hello is None:
                self.hello = perf_counter_ns()
            elif payload[:2] == b'\0\4':
                self.complete_tick = perf_counter_ns()
                self.live = sum(x[0] for x in self.allocations.values())
        return super().dispatch_frame(channel, flags, payload)

    def GetSystemTimeAsFileTime(self, output, *args):
        self.clock_reads += 1
        if self.clock_reads <= self.unset:
            self.cpu.mem_write(output, bytes(8))
            return 0
        if self.clock_reads == 2:
            self.clock += self.jump
        return super().GetSystemTimeAsFileTime(output, *args)


def run(tmp, deps, a009=False, *, candidate=None, dev48=False, dev49=False, audio50=None):
    def cmd(*args):
        return subprocess.run(['C:/Program Files/Git/usr/bin/openssl.exe', *args], cwd=tmp,
                              check=True, capture_output=True).stdout
    def pem(name):
        return (tmp/(name + '.pem')).read_bytes()
    def digest(name):
        return sha256(ssl.PEM_cert_to_DER_cert(pem(name).decode())).hexdigest()
    for authority in ('ca', 'foreign'):
        cmd('req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '2',
            '-subj', '/CN=' + authority, '-addext', 'basicConstraints=critical,CA:TRUE',
            '-out', authority+'.pem', '-keyout', authority+'.key')
    for name in ('client', 'first', 'second', 'wrong', 'wrongusage', 'unknown', 'duplicate',
                 'intermediate', 'via', 'as_ca'):
        authority = {'unknown': 'foreign', 'via': 'intermediate'}.get(name, 'ca')
        subject = {'client':'/CN=client', 'wrong':'/O=Other', 'duplicate':'/O=CarService/O=Other'}.get(
            name, '/O=CarService')
        usage = 'clientAuth' if name in ('wrongusage', 'client') else 'serverAuth'
        is_ca = name in ('intermediate', 'as_ca')
        constraints = 'basicConstraints=critical,CA:' + ('TRUE' if is_ca else 'FALSE')
        (tmp/'usage.cnf').write_text(constraints+'\nextendedKeyUsage='+usage+'\n')
        cmd('req', '-new', '-newkey', 'rsa:2048', '-nodes', '-subj', subject,
            '-out', name+'.csr', '-keyout', name+'.key')
        cmd('x509', '-req', '-in', name+'.csr', '-CA', authority+'.pem', '-CAkey', authority+'.key',
            '-CAcreateserial', '-days', '2' if name == 'client' else '1', '-extfile', 'usage.cnf',
            '-out', name+'.pem')
    profile = tmp/'service.json'
    profile.write_text(json.dumps(dict(client=digest('client'), ca=digest('ca'), service='CarService',
                                       ca_der=ssl.PEM_cert_to_DER_cert(pem('ca').decode()).hex())))
    from build_ce_usb import device_identity_header
    for name, pin in [('foreign', 'ca'), ('first', 'first')]:
        invalid = tmp/'invalid.json'
        invalid.write_text(json.dumps(dict(client=digest('client'), ca=digest(pin), service='CarService',
                                           ca_der=ssl.PEM_cert_to_DER_cert(pem(name).decode()).hex())))
        try:
            device_identity_header(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError('accepted invalid enrollment')
    current = build_enrolled(tmp, deps, profile, True, a009, dev47=candidate is not None and not (dev48 or dev49), dev48=dev48, dev49=dev49, audio50=audio50)
    previous = WORKER/'i30usb.dll'
    assert sha256(previous.read_bytes()).hexdigest() == NEW[DRIVER]
    assert 'i30-aare-peer-sha256.txt'.encode('utf-16le') not in current.read_bytes()
    frames = [f for f, _ in ce.stress_frames(30, 12, motion=True)]
    files = {'i30-aare-ca.pem': pem('ca'), 'i30-aare-client.pem': pem('client'),
             'i30-aare-client-key.pem': (tmp/'client.key').read_bytes()}
    def trial(name, dll=current, failure=None, unset=0, jump=0, override=None, at=None, delay=7900, late=False):
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ctx.maximum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(tmp/(name+'.pem'), tmp/(name+'.key'))
        ctx.load_verify_locations(cafile=str(tmp/'ca.pem'))
        ctx.verify_mode = ssl.CERT_REQUIRED
        creds = files.copy()
        if dll == previous:
            creds['i30-aare-peer-sha256.txt'] = digest('first').encode()
        else:
            del creds['i30-aare-ca.pem']
        creds.update(override or {})
        if candidate:
            return candidate(dll, creds, ctx, frames)
        g = Timed(dll, creds, ctx, frames, False, False)
        g.unset, g.jump, g.user_exit, g.slot_count = unset, jump, True, 4
        g.discovery_delay_ms = delay
        if at is not None:
            g.clock = at
        g.music, g.guide = b'\x20\x4e\xe0\xb1'*960, b'\x70\x17'*320
        g.attach()
        assert not g.allocations
        if dll == current:
            assert not any('SHA-256:' in line for line in g.debug)
        if late:
            assert g.authenticated and g.complete_tick and not g.projected
            assert any('USB write deadline reached' in line for line in g.debug)
            print('late discovery blocked within original budget', flush=True)
            return
        if failure:
            assert g.complete_tick is None and not g.services and not g.projected
            assert any(failure in line for line in g.debug), g.debug[-5:]
            print('blocked', name, failure, flush=True)
            return
        assert g.authenticated and g.retired and g.replied and g.video_acks == g.projected == 12, (g.authenticated,g.retired,g.replied,g.video_acks,g.projected,g.debug[-5:])
        assert g.accepted[0] == b'\xf8\x2a\xe8\x03'*960
        assert [e[:3] for e in g.touch_reports] == list(g.gesture)
        assert g.clock_reads == 2 + unset
        return [g.session_size, g.live, g.peak_bytes, round((g.complete_tick-g.config)/1e6,3),
                round((g.complete_tick-g.hello)/1e6,3)]
    if candidate:
        return trial('first')
    print('first', trial('first'), flush=True)
    if a009:
        print('RTC recovered after 2s', trial('first', unset=20, delay=5000), flush=True)
    else:
        print('rotated', trial('second'), flush=True)
        trial('second', previous, 'fingerprint does not match')
        for name in ('wrong', 'wrongusage', 'duplicate'):
            trial(name, failure='service identity or usage rejected')
        trial('unknown', failure='no trusted anchor')
        trial('as_ca', failure='service identity or usage rejected')
        trial('via', failure='no trusted anchor')
        (tmp/'via.pem').write_bytes(pem('via') + pem('intermediate'))
        print('signed intermediate', trial('via'), flush=True)
        trial('first', override={'i30-aare-ca.pem':pem('foreign')})
        trial('unknown', failure='no trusted anchor', override={'i30-aare-ca.pem':pem('foreign')})
        trial('first', failure='enrollment mismatch', override={'i30-aare-client.pem':pem('second')})
    trial('first', failure='UTC unavailable', unset=30 if a009 else 20)
    trial('first', unset=3, late=True)
    print('RTC recovered', trial('first', unset=3, delay=7000), flush=True)
    trial('first', failure='UTC changed or expired', jump=3600)
    trial('first', failure='UTC changed or expired', jump=-5)
    trial('first', failure='UTC unavailable', at=946684800)
    trial('first', failure='trust CA outside device UTC validity', at=4102444800)
    end = cmd('x509', '-in', 'first.pem', '-enddate', '-noout').decode().strip()
    expiry = ssl.cert_time_to_seconds(end.split('=',1)[1])
    trial('first', failure='phone certificate rejected at guest UTC', at=expiry+1)
    trial('first', failure='UTC changed or expired', at=expiry-1, jump=2)
    if a009:
        return
    times = {'before':[], 'after':[]}
    for i in range(5):
        for key in (('before','after') if i%2==0 else ('after','before')):
            times[key].append(trial('first', previous if key=='before' else current))
            print(key, times[key][-1], flush=True)
    for key, rows in times.items():
        print(key,'median',list(map(statistics.median,zip(*rows))))


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    with TemporaryDirectory(prefix='oasis41-') as tmp:
        run(Path(tmp), Path(sys.argv[1]), '--a009' in sys.argv[2:])
