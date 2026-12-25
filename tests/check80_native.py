"""Closed PC loop, no USB. Exercise the native AAP receiver through mutual TLS 1.2."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
from time import perf_counter, sleep

import av
from i30_receiver import schema
from i30_receiver.mock import mock_client, synthetic_h264, test_identity as identity
from i30_receiver.platform import DiagnosticSink, Platform, quiet
from i30_receiver.protocol import (CTL, SHARED, SOURCE, GUIDANCE_CHANNEL, Stage, ProtocolSession,
                                   ctrl, media, codec)
from i30_receiver.tls import TlsRecords
from i30_receiver.wire import CONTROL, ENCRYPTED, FrameReader, Message, Reassembler, encode
from oasis50_compare import packets, wrap


class Output:
    """Receive one ADTS AU per DATA. Keep no media outside this process."""
    streams = ('audio', 'guidance')

    def __init__(self):
        self.decoder = None
        self.counts = Counter()
        self.digest = sha256()

    def clear(self, kind):
        if kind == 'audio':
            self.decoder = None

    def close(self):
        self.clear('audio')

    def push(self, kind, data):
        if kind == 'audio':
            if (len(data) < 8 or data[:3] != b'\xff\xf1\x4c' or data[3] >> 6 != 2
                    or (int.from_bytes(data[3:6], 'big') >> 5) & 8191 != len(data) or data[6] & 3):
                raise ValueError('not a single LC 48k stereo ADTS AU')
            if self.decoder is None:
                self.decoder = av.CodecContext.create('aac_fixed', 'r')
            frame, = self.decoder.decode(av.Packet(data))
            if (frame.sample_rate, frame.samples, frame.layout.name) != (48000, 1024, 'stereo'):
                raise ValueError('decoder output changed')
            for p in frame.planes:
                self.digest.update(bytes(p)[:4096])
        elif kind != 'guidance' or len(data) != 640:
            raise ValueError('expected 20ms mono guidance')
        self.counts[kind] += 1


class Native(ProtocolSession):
    """Isolated diagnostics only. Do not change the default PCM receiver."""
    def __init__(self, send, tls):
        super().__init__(send, None, Platform(), DiagnosticSink(quiet), quiet, audio=Output())
        self.channels[4].codec = codec('AUDIO_AAC_LC_ADTS')
        self.channels[6] = self.channels.pop(GUIDANCE_CHANNEL)
        self.tls = tls
        self.stage = Stage.DISCOVERY

    def handle_control(self, code, payload):
        if code != ctrl('AUDIO_FOCUS_REQUEST'):
            return super().handle_control(code, payload)
        mode = schema.parse(CTL+'AudioFocusRequest', payload).audio_focus_type
        # CE foreground, USB enabled, accessible sink. No local media key injection.
        self.audio_focused = mode in (1, 2, 3)
        if not self.audio_focused:
            self.audio.close()
        state = 6 if mode == 1 else 2 if self.audio_focused else 3
        self.emit(ctrl('AUDIO_FOCUS_NOTIFICATION'),
                  schema.message(CTL+'AudioFocusNotification')(focus_state=state, unsolicited=False))


class Loop:
    def __init__(self, creds):
        cert, key, context = creds
        client = mock_client(cert, key)()
        self.peer = TlsRecords(context, server=True)
        data = b''
        for _ in range(8):
            data = client.handshake(data)
            if self.peer.ready:
                break
            data = self.peer.handshake(data)
        if not client.ready or not self.peer.ready or client.negotiated()[0] != 'TLSv1.2':
            raise ValueError('client/server handshake')
        self.reader, self.assembler = FrameReader(), Reassembler()
        self.answers = []
        self.hu = Native(self.receive, client)

    def receive(self, data, timeout):
        for f in self.reader.feed(data):
            msg = self.assembler.push(f, self.peer.decrypt(f.payload))
            if msg:
                self.answers.append(msg)

    def send(self, ch, code, payload, *, control=False):
        raw = payload if isinstance(payload, bytes) else payload.SerializeToString()
        msg = Message(ch, ENCRYPTED | (CONTROL if control else 0), code, raw)
        assert not self.answers
        for f in encode(msg, self.peer.encrypt, 1024):
            self.hu.feed(f[:3])
            self.hu.feed(f[3:])
        if self.answers:
            answer, = self.answers
            self.answers.clear()
            assert answer.channel == ch
            return answer

    def focus(self, mode):
        reply = self.send(0, ctrl('AUDIO_FOCUS_REQUEST'),
                          schema.message(CTL+'AudioFocusRequest')(audio_focus_type=mode))
        assert reply.code == ctrl('AUDIO_FOCUS_NOTIFICATION')
        return schema.parse(CTL+'AudioFocusNotification', reply.payload).focus_state

    def start(self):
        m = self.send(0, ctrl('SERVICE_DISCOVERY_REQUEST'), schema.message(CTL+'ServiceDiscoveryRequest')())
        response = schema.parse(CTL+'ServiceDiscoveryResponse', m.payload)
        advertised = {s.id: s.media_sink_service.available_type for s in response.channels}
        assert advertised == {3: codec('VIDEO_H264_BP'), 4: 4, 6: 1}
        for ch, typ in advertised.items():
            self.send(ch, ctrl('CHANNEL_OPEN_REQUEST'),
                      schema.message(CTL+'ChannelOpenRequest')(service_id=ch, priority=0), control=True)
            m = self.send(ch, media('SETUP'), schema.message(SHARED+'Setup')(type=typ))
            cfg = schema.parse(SHARED+'Config', m.payload)
            assert m.code == media('CONFIG') and cfg.max_unacked == 1 and list(cfg.configuration_indices) == [0]
            assert self.send(ch, media('START'),
                             schema.message(SHARED+'Start')(session_id=128+ch, configuration_index=0)) is None
        assert self.focus(1) == 6

    def packet(self, ch, stamp, data):
        m = self.send(ch, media('DATA'), pack('>Q', stamp)+data)
        assert m.code == media('ACK')
        a = schema.parse(SOURCE+'Ack', m.payload)
        assert (a.session_id, a.ack) == (128+ch, 1)

    def finish(self):
        for ch in (3, 4, 6):
            assert self.send(ch, media('STOP'), schema.message(SHARED+'Stop')()) is None
        assert self.focus(4) == 3
        self.hu.shutdown()
        assert self.answers.pop().code == ctrl('BYEBYE_REQUEST')
        self.send(0, ctrl('BYEBYE_RESPONSE'), schema.message(CTL+'ByeByeResponse')())
        assert self.hu.graceful and self.hu.stage == Stage.CLOSED and not self.hu.assembler.pending
        self.hu.release_channels()


def compare(creds, music, video, percent, shared, *, factory=Loop):
    link = factory(creds)
    link.start()
    # Wall-clock admission before TLS input. One in-flight message per channel.
    # Shared case delays the whole reader. Independent case paces only the AAC producer.
    dur = len(music)*1024/48000
    frames = int(dur*30)
    events = [(i*1024/48000, 4, d) for i, d in enumerate(music)]
    events += [(i/30, 3, video[i % len(video)]) for i in range(frames)]
    events += [(dur/4+i*.020, 6, bytes(640)) for i in range(8)]
    def schedule(e):
        return e[0] * (100/percent if not shared and e[1] == 4 else 1)
    start = perf_counter()
    gate = 0
    video_ack = []
    acks = Counter()
    cost = 0
    for stamp, ch, data in sorted(events, key=schedule):
        due = max(schedule((stamp, ch)), gate)
        wait = start+due-perf_counter()
        if wait > 0:
            sleep(wait)
        t = perf_counter()
        link.packet(ch, round(stamp*1e6), data)
        now = perf_counter()
        cost += now-t
        acks[ch] += 1
        if ch == 4 and shared:
            gate = acks[ch]*1024/48000*100/percent
        if ch == 3:
            video_ack.append(now-start)
    elapsed = perf_counter()-start
    link.finish()
    out = link.hu.audio
    assert out.counts == {'audio': len(music), 'guidance': 8}
    assert acks == {3: frames, 4: len(music), 6: 8}
    return dict(rate=percent, limit='reader' if shared else 'music_only', ack=dict(acks),
                pcm=out.digest.hexdigest(), video_by_deadline=sum(t <= dur for t in video_ack),
                max_video_gap_ms=round(1000*max(b-a for a,b in zip(video_ack,video_ack[1:])),2),
                elapsed_ms=round(1000*elapsed,2), inside_ms=round(cost*1000,2))


if __name__ == '__main__':
    parser = ArgumentParser()
    parser.add_argument('openssl', type=Path)
    args = parser.parse_args()
    if not __debug__:
        raise ValueError('assertions required')
    music, video = [wrap(bytes(p)) for p in packets()]*3, synthetic_h264(av)
    results = []
    with identity(args.openssl) as creds:
        for percent in (100, 70, 50, 30):
            for shared in (True, False):
                r = compare(creds, music, video, percent, shared)
                results.append(r)
                print(json.dumps(r), flush=True)
    assert len({r['pcm'] for r in results}) == 1
