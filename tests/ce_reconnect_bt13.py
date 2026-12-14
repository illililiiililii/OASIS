"""Replay setup faults and stalled and responsive peers on one linked ARM USB DLL.
No CE runtime, phone, ADB or live USB. The host explicitly reissues Attach.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import ssl
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from measure_ce_pipeline import Bench, ce, test_identity


class Observed(Bench):
    def send_video(self, index):
        self.sent.append(index)
        super().send_video(index)

    def video_reply(self, flags, message):
        if message[:2] == b'\x80\x08':
            self.focus.append((message[3], message[5]))
            # In one control, the simulated sender keeps the running stream
            # after a solicited confirmation of the same video focus.
            if self.continuous and len(self.focus) == 2 and self.focus == [(1, 1), (1, 0)]:
                return
        super().video_reply(flags, message)


def replay(path, cert, key, peer, legacy, continuous=False):
    pem = cert.read_bytes()
    pin = sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
    files = {'i30-aare.opt': b'1\n', 'i30-aare-ca.pem': pem, 'i30-aare-client.pem': pem,
             'i30-aare-client-key.pem': key.read_bytes(), 'i30-aare-peer-sha256.txt': pin+b'\r\n',
             'i30-aa-accel.opt': b'S'}
    if not legacy:
        del files["i30-aare.opt"]
    print("legacy marker present", legacy)
    frames = [p for p,_ in ce.stress_frames(30, 6, motion=True)]
    guest = Observed(path, files, peer, frames, False, False)
    guest.focus, guest.sent, guest.continuous = [], [], continuous
    guest.events.update({31:'Version', 32:'AuthFailed'})
    for attempt, case in enumerate(("second-pipe-fails", "read-timeout", "version", "version", "version")):
        if attempt:
            guest.reconnect(peer)
        guest.case = case
        guest.silent = attempt in (2, 3)
        before = guest.ms
        opens = len(guest.opened)
        result = guest.attach()
        assert result['accepted'] == (attempt != 0)
        assert len(guest.opened) == opens + (1 if attempt == 0 else 2)
        assert not guest.allocations and not guest.pipes and not guest.transfers
        print('attach', attempt+1, 'elapsed_guest_ms', guest.ms-before, guest.signaled,
              'ACK', guest.video_acks, 'authenticated', guest.authenticated)
        if attempt in (0, 1):
            assert not guest.authenticated and not guest.task and not guest.projected
            assert guest.signaled == ['Switch', 'Failure']
            assert guest.ms-before == (3000 if attempt else 0)
        elif guest.silent:
            assert not guest.authenticated and not guest.task and not guest.projected
            assert guest.ms-before == 8000
            assert guest.signaled == ['Switch','Version','AuthFailed','Ready']
            assert 'i30 CE TLS ClientHello sent.' in guest.debug
            assert 'i30 CE USB read deadline reached.' in guest.debug
            assert 'i30 CE Android Auto AUTH_COMPLETE sent.' not in guest.debug
        else:
            assert guest.authenticated and guest.closed_gracefully and guest.input_bound
            print('video focus (grant, unsolicited)', guest.focus, 'input indices', guest.sent)
            assert guest.focus == ([(1, 0)] if legacy else [(1, 1), (1, 0)])
            expected = list(range(len(frames)))
            if not (legacy or continuous):
                expected.insert(0, 0)
            assert guest.sent == expected
            assert guest.video_acks == guest.projected == len(guest.sent)
            assert [r[:3] for r in guest.touch_reports] == list(guest.gesture)
            assert 'AuthFailed' not in guest.signaled
            assert guest.exited == bool(guest.task)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('driver', type=Path)
    p.add_argument('rom', type=Path)
    p.add_argument('openssl', type=Path)
    a = p.parse_args()
    if not __debug__:
        p.error('Enable assertions')
    ce.FORMAT = a.rom
    with test_identity(a.openssl) as (cert, key, peer):
        replay(a.driver, cert, key, peer, True)
        replay(a.driver, cert, key, peer, False)
        replay(a.driver, cert, key, peer, False, True)
