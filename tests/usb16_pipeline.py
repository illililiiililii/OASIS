"""OASIS bench-only linked ARM replay. No CE instance, phone, or live USB."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import ssl
import struct

from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3

from ce_reconnect_bt13 import Observed, ce, test_identity
from verify_fallback15 import predictive


class Checked(Observed):
    """Check the ARM32 VideoWorker slot at both event boundaries and wire ACK."""
    def on_exchange(self, cpu, address, size, _):
        assert not self.worker and self.live is None and self.incoming is None
        self.incoming = cpu.reg_read(UC_ARM_REG_R1)
        assert cpu.reg_read(UC_ARM_REG_R2) == len(self.frames[self.video_acks]) + 10
        spare = cpu.reg_read(UC_ARM_REG_R3)
        assert spare == self.task[1] + 28
        assert self.word(spare) == (self.queued[-1][0] if self.queued else 0)
        assert self.word(spare) != self.incoming

    def send_video(self,index):
        if self.damage and index == 2:
            # Stop scheduling an extra focus message for the corrupt AU.
            self.focus_probe = False
            start = len(self.pending)
            super().send_video(index)
            assert self.pending[start] == 3 and self.pending[start+1]&3 == 1
            last = start + 8 + int.from_bytes(self.pending[start+2:start+4],'big')
            assert self.pending[last] == 3 and self.pending[last+1]&3 == 2
            assert last+4+int.from_bytes(self.pending[last+2:last+4],'big') == len(self.pending)
            self.pending[-1] ^= 1
        else:
            super().send_video(index)

    def slot(self, before=True):
        job = self.task[1]
        data, capacity, size = struct.unpack('<III', self.cpu.mem_read(job+28, 12))
        prefix = self.word(job+44) if self.exchange else 0
        assert prefix == (10 if self.exchange else 0)
        assert capacity >= size + prefix and data
        # h264bsd removes emulation prevention bytes in place after admission.
        if before:
            assert self.cpu.mem_read(data+prefix, size) == self.frames[self.video_acks]
        return data, capacity, size

    def EventModify(self, h, op, *_):
        if self.task and op == 3:
            job = self.task[1]
            if h == self.ready and not self.handles[self.word(job+12)][1]:
                assert not self.worker and not self.live and len(self.queued) == self.video_acks
                self.live = self.slot()
                if self.exchange:
                    assert self.live[0] == self.incoming
                    self.incoming = None
                self.queued.append(self.live)
            elif h == self.word(job+8):
                assert self.worker and self.live == self.slot(False)
                assert self.finished == self.video_acks
                self.finished += 1
        return super().EventModify(h, op)

    def video_reply(self, flags, message):
        if message[:2] == b'\x80\x04':
            assert not self.worker and self.finished == self.video_acks + 1
            assert self.live == self.slot(False) and self.projected == self.finished
            self.live = None
        super().video_reply(flags, message)

    def dispatch_secure(self, channel, flags, msg):
        if self.started_video and channel == 0 and msg[:2] == b'\x00\x13':
            assert self.live == self.slot() and self.video_acks == self.finished
        super().dispatch_secure(channel, flags, msg)


class LocalExit(Checked):
    """The user closes the UI at the last ACK instead of a phone-side disconnect."""
    requested = False
    local_open = False
    replies = 0
    silent_exit = False
    retired = False

    def EventModify(self, handle, operation, *_):
        if handle == 3:
            assert operation == 3 and self.closed_gracefully and self.requested
            self.retired = True
            return 1
        return super().EventModify(handle, operation)

    def CreateEventW(self, attrs, manual, initial, name, *_):
        if name and self.text(name) == 'I30AA.GD13MY.061.USB.LocalExit':
            assert manual and not initial and not self.local_open
            self.event_error = 0
            self.local_open = True
            self.requested = False
            return 0x1919
        return super().CreateEventW(attrs, manual, initial, name)

    def WaitForSingleObject(self, handle, ms, *_):
        if handle == 3 and self.retired:
            assert not ms
            return 0
        if handle == 0x1919:
            assert self.local_open and not ms
            return 0 if self.requested else 258
        return super().WaitForSingleObject(handle, ms)

    def CloseHandle(self, handle, *_):
        if handle == 0x1919:
            assert self.local_open
            self.local_open = False
            return 1
        return super().CloseHandle(handle)

    def end_video(self):
        assert self.local_open and self.video_acks == len(self.frames)
        self.requested = True

    def dispatch_secure(self, channel, flags, msg):
        if not channel and msg[:2] == b'\x00\x0f':
            assert self.requested and msg == b'\x00\x0f\x08\x01'
            self.replies += 1
            if self.silent_exit:
                self.ms += 501
                self.service_frame(b'\x00\x0b\x08\x7b')
                return
        super().dispatch_secure(channel, flags, msg)


def replay(dll, frames, cert, key, peer, short, damage, local=None):
    pem = cert.read_bytes()
    pin = sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
    files = {'i30-aare-ca.pem':pem, 'i30-aare-client.pem':pem,
             'i30-aare-client-key.pem':key.read_bytes(), 'i30-aare-peer-sha256.txt':pin+b'\r\n',
             'i30-aa-accel.opt':b'S'}
    guest = (LocalExit if local else Checked)(dll, files, peer, frames, False, False)
    guest.silent_exit = local == "timeout"
    profile = json.loads(dll.with_name('abi.json').read_bytes())[dll.name]
    if profile.get('oasis19_read_limit'):
        assert guest.max_read == 4096 and profile['oasis19_read_limit'] == 8192
        assert profile['sha256'] == sha256(dll.read_bytes()).hexdigest()
        guest.max_read = 8192
    guest.exchange = profile.get('worker_exchange', False)
    guest.incoming = None
    if guest.exchange:
        addr = guest.base + guest.rvas['exchange_media']
        guest.cpu.hook_add(UC_HOOK_CODE, guest.on_exchange, begin=addr, end=addr)
    guest.damage = damage
    guest.sent, guest.focus, guest.continuous = [], [], True
    guest.live, guest.queued, guest.finished = None, [], 0
    guest.fragment, guest.focus_probe = short, True
    guest.bt_mic_format = True
    guest.optional_channels.append(5)
    guest.events.update({31:'Version', 32:'AuthFailed'})
    for index, fault in enumerate(('second-pipe-fails', 'read-timeout', 'version', 'version')):
        if index:
            guest.reconnect(peer)
        guest.case = fault
        guest.silent = index == 2
        before = guest.ms
        result = guest.attach()
        assert result['accepted'] == (index != 0)
        assert not (guest.allocations or guest.pipes or guest.transfers)
        if index < 3:
            assert not guest.authenticated and not guest.task and not guest.video_acks
            assert guest.ms-before == [0,3000,8000][index]
            if guest.silent:
                assert guest.signaled == ['Switch','Version','AuthFailed','Ready']
                assert 'i30 CE TLS ClientHello sent.' in guest.debug
    n = len(frames)
    if local:
        assert not guest.local_open and guest.requested and guest.replies == 1
        assert guest.closed_gracefully == (local == 'reply')
        assert guest.video_acks == guest.finished == guest.projected == n and guest.exited
        assert not guest.live and not guest.worker and all(h[2] for h in guest.handles.values())
        assert guest.retired == (local == 'reply')
        if guest.retired:
            before = len(guest.wire_writes), len(guest.signaled), guest.calls['close_transfer']
            assert not guest.attach()['accepted']
            assert before == (len(guest.wire_writes), len(guest.signaled), guest.calls['close_transfer'])
            guest.retired = False  # next listener owns a new manual-reset event
        guest.silent_exit = False
    if damage:
        assert guest.incoming is None and guest.authenticated and not guest.closed_gracefully and guest.input_bound
        assert guest.sent == [0,1,2] and guest.projected == guest.finished == guest.video_acks == 2
        assert not guest.live and guest.exited and all(h[2] for h in guest.handles.values())
        assert guest.control_order == [(0,0),(1,1)]
        assert guest.capture_queries == 1 and not guest.playback_queries
        assert not guest.worker and not any(guest.stack)
    if damage or local:
        # Only clear host counters and the already-exited simulated thread.
        # Preserve ARM heap arena, DLL, globals, open process events and clock.
        guest.reconnect(peer)
        guest.damage = False
        guest.started_video = guest.finished = 0
        guest.audio_focus_denied = guest.exited = False
        guest.focus_probe = True
        guest.task = guest.resume = guest.ready = None
        guest.focus.clear()
        guest.sent.clear()
        guest.control_order.clear()
        guest.queued.clear()
        guest.video_reads.clear()
        guest.pixels = sha256()
        guest.short_reads = guest.capture_queries = 0
        assert guest.attach()['accepted']
        assert not (guest.allocations or guest.pipes or guest.transfers)
    if local:
        assert guest.replies == 2 and not guest.local_open and guest.requested
    assert guest.incoming is None and guest.authenticated and guest.closed_gracefully and guest.input_bound
    assert guest.video_acks == guest.finished == guest.projected == len(guest.queued) == n
    assert guest.exited and not guest.live and all(h[2] for h in guest.handles.values())
    assert guest.sent == list(range(n)) and guest.focus == [(1,1),(1,0)]
    assert guest.control_order == [(i,i) for i in range(n)]
    assert [r[:3] for r in guest.touch_reports] == list(guest.gesture)
    assert guest.playback_queries == 0 and guest.capture_queries == 1 and guest.audio_focus_denied
    assert (guest.short_reads > 0) == (short and guest.max_read > 512)
    ptrs = [a for a,_,_ in guest.queued]
    if guest.exchange:
        assert all(a != b for a,b in zip(ptrs,ptrs[1:]))
    return dict(local=local, reattached_after_damage=damage, sha256=sha256(dll.read_bytes()).hexdigest(), exchange=guest.exchange,
                channels=[c.id for c in guest.services.channels], peak=guest.peak_bytes,
                frames=n, touches=len(guest.touch_reports), pixels=guest.pixels.hexdigest(),
                reads=dict(guest.video_reads), short=guest.short_reads,
                slots=[ptrs.index(p) for p in ptrs], capacity=[c for _,c,_ in guest.queued])


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Assertions required')
    p = argparse.ArgumentParser()
    p.add_argument('rom', type=Path)
    p.add_argument('openssl', type=Path)
    p.add_argument('dll', type=Path, nargs='+')
    p.add_argument('--short', action='store_true')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--damage', action='store_true')
    mode.add_argument('--local', choices=['reply', 'timeout'])
    args = p.parse_args()
    ce.FORMAT = args.rom
    sample = predictive()[:6]
    print('input',sha256(b''.join(sample)).hexdigest(), list(map(len,sample)), flush=True)
    with test_identity(args.openssl) as identity:
        hashes=set()
        for path in args.dll:
            row = replay(path,sample,*identity,args.short,args.damage,args.local)
            print(json.dumps(row),flush=True)
            hashes.add(row['pixels'])
        assert len(hashes) == 1
