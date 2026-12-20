"""Exercise Bluetooth-priority audio OPEN/SETUP during repeated authenticated ARM AA sessions.

A fresh TLS peer is attached to the same ARM address space on each run.
This does not simulate the phone leaving or re-entering accessory mode.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import ssl

from measure_ce_pipeline import Bench, ce, test_identity


class StockAudio(Bench):
    outbound_channels = (0, 1, 3, 4, 5)

    # Device workers may open the manual shutdown event. In this fixture
    # only the peer initiates GOODBYE. Never signal a request on its behalf.
    local_exit_open = False
    exit_handle = 0x7aac

    def CreateEventW(self, attrs, manual, initial, name, *args):
        if name and self.text(name).endswith('.USB.LocalExit'):
            assert not attrs and manual and not initial and not self.local_exit_open
            self.local_exit_open = True
            self.event_error = 0
            return self.exit_handle
        return super().CreateEventW(attrs, manual, initial, name, *args)

    def WaitForSingleObject(self, handle, timeout, *args):
        if handle == self.exit_handle:
            assert self.local_exit_open and timeout == 0
            return 258
        return super().WaitForSingleObject(handle, timeout, *args)

    def CloseHandle(self, handle, *args):
        if handle == self.exit_handle:
            assert self.local_exit_open
            self.local_exit_open = False
            return 1
        return super().CloseHandle(handle, *args)

    def begin(self, index):
        self.order = [5, 4] if index % 2 else [4, 5]
        self.bt_mic_format = True
        self.optional_channels = [2, 4, 5]
        self.configured = []
        self.denials = 0
        self.capture_queries = self.playback_queries = 0
        self.audio_focus_denied = False
        self.started_video = 0
        self.pixels = sha256()
        self.task = self.resume = self.ready = None
        self.exited = False
        self.log.clear()

    def dispatch_secure(self, channel, flags, message):
        if channel == 0 and message[:2] == b'\x00\x06':
            from i30_receiver import schema
            self.services = schema.parse(schema.CTL + 'ServiceDiscoveryResponse', message[2:])
            assert [item.id for item in self.services.channels] == [3, 1, *self.optional_channels]
            for target in (1, *self.order):
                self.service_frame(bytes((0, 7, 8, 0, 16, target)), target, 4)
            return
        if channel in (4, 5):
            if message == b'\x00\x08\x08\x00':
                assert flags == 15
                self.service_frame(b'\x80\x00\x08\x01', channel)
                return
            assert flags == 11 and message == b'\x80\x03\x08\x02\x10\x01\x1a\x01\x00'
            self.configured.append(channel)
            if len(self.configured) == 2:
                assert self.configured == self.order
                self.service_frame(b'\x00\x12\x08\x01')
            return
        if channel == 0 and message[:2] == b'\x00\x13':
            assert message == b'\x00\x13\x08\x03\x10\x00'
            self.denials += 1
            if self.denials < 4:
                self.service_frame(bytes((0, 18, 8, self.denials + 1)))
                return
        super().dispatch_secure(channel, flags, message)


def verify(build, files, peer, frames, runs):
    dll = build / 'i30usb.dll'
    guest = StockAudio(dll, files, peer, frames, False, False)
    retained = None
    results = []
    for index in range(runs):
        if index:
            guest.reconnect(peer)
        # The Unicorn test heap is a bump allocator. Recycle its address
        # range only after proving that every session mapping was released.
        assert not guest.allocations
        assert all(end < guest.heap or start >= guest.next_heap
                   for start, end, _ in guest.cpu.mem_regions())
        guest.next_heap = guest.heap
        guest.begin(index)
        guest.attach()
        assert guest.authenticated and guest.closed_gracefully and guest.input_bound
        assert not guest.local_exit_open
        assert guest.audio_focus_denied and guest.denials == 4 and guest.configured == guest.order
        assert guest.playback_queries == 0 and guest.capture_queries == 1
        assert guest.projected == guest.video_acks == len(frames)
        assert [event[:3] for event in guest.touch_reports] == list(guest.gesture)
        assert not (guest.allocations or guest.pipes or guest.transfers or any(guest.stack))
        assert not (guest.video_active or guest.touch_armed) and bool(guest.task) == guest.exited
        assert all(record[2] for record in guest.handles.values())
        if retained is None:
            retained = set(guest.handles)
        assert set(guest.handles) == retained and len(retained) <= 1
        results.append(dict(config_order=guest.order, pixels=guest.pixels.hexdigest(), frames=guest.projected,
                            acks=guest.video_acks, touches=len(guest.touch_reports),
                            wave_in_format=guest.capture_queries, wave_out=guest.playback_queries,
                            focus_loss_replies=guest.denials, peak=guest.peak_bytes,
                            mapped_span=guest.next_heap - guest.heap,
                            retained_named_events=len(retained)))
    return dict(dll=sha256(dll.read_bytes()).hexdigest(), sessions=results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rom-exports', type=Path, required=True)
    parser.add_argument('--openssl', type=Path, required=True)
    parser.add_argument('--sessions', type=int, default=3)
    parser.add_argument('builds', type=Path, nargs='+')
    args = parser.parse_args()
    if not __debug__ or args.sessions < 2:
        parser.error('Requires assertions and two or more sessions')
    ce.FORMAT = args.rom_exports
    frames = [f for f, _ in ce.stress_frames(30, 12, motion=True)]
    with test_identity(args.openssl) as (cert, key, peer):
        pem = cert.read_bytes()
        pin = sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
        files = {'i30-aare.opt': b'1\n', 'i30-aare-ca.pem': pem, 'i30-aare-client.pem': pem,
                 'i30-aare-client-key.pem': key.read_bytes(), 'i30-aare-peer-sha256.txt': pin + b'\r\n'}
        result = [verify(build, files, peer, frames, args.sessions) for build in args.builds]
        assert len({s['pixels'] for run in result for s in run['sessions']}) == 1
        print(json.dumps(dict(h264=sha256(b''.join(frames)).hexdigest(), results=result), indent=2))
