"""Interleave channels at AAP frame boundaries, never reorder serialized TLS bytes."""
from pathlib import Path
from struct import pack
import sys
import av
from check80_native import (Loop, identity, synthetic_h264, wrap, packets, SOURCE,
                            media, schema, Message, ENCRYPTED, encode)


def run(creds, after_first, *, factory=Loop):
    link = factory(creds)
    link.start()
    seen = []
    original = link.hu.sink.packet

    def track(number, kind, timestamp, payload):
        if number == 3:
            seen.append((timestamp, payload))
        return original(number, kind, timestamp, payload)

    link.hu.sink.packet = track
    audio = link.hu.audio
    data = [wrap(bytes(p)) for p in packets()]
    pictures = synthetic_h264(av)
    assert len(data) >= 9 and len(pictures) == 3
    for i, pic in enumerate(pictures):
        msg = Message(3, ENCRYPTED, media('DATA'), pack('>Q', i*33333)+pic)
        # Keep the generator lazy. TLS sequence numbers follow actual wire order.
        fragments = encode(msg, link.peer.encrypt, 512)
        if after_first:
            link.hu.feed(next(fragments))
        pending = link.hu.assembler.pending
        assert set(pending) == ({3} if after_first else set())
        before = link.hu.assembler.reserved
        assert before == (10+len(pic) if after_first else 0)
        assert not link.answers and len(seen) == i
        for j in range(3):
            seq = i*3+j
            if j == 1:
                assert audio.decoder is not None
                assert link.focus(4) == 3 and audio.decoder is None
                assert link.focus(1) == 6 and link.hu.channels[4].session_id == 132
            link.packet(4, round(seq*1024e6/48000), data[seq])
            assert audio.counts['audio'] == seq+1 and audio.decoder is not None
            if j == 1:
                link.packet(6, seq*20000, bytes(640))
            assert link.hu.assembler.reserved == before and len(seen) == i
        for frame in fragments:
            # Last byte belongs to this record, earlier fragments cannot earn an ACK.
            link.hu.feed(frame[:-1])
            assert not link.answers and len(seen) == i
            link.hu.feed(frame[-1:])
        answer, = link.answers
        link.answers.clear()
        assert (answer.channel, answer.code) == (3, media('ACK'))
        ack = schema.parse(SOURCE+'Ack', answer.payload)
        assert (ack.session_id, ack.ack) == (131, 1)
        assert len(seen) == i+1 and seen[-1] == (i*33333, pic)
        assert not pending and not link.hu.assembler.reserved
    link.finish()
    assert audio.decoder is None and audio.counts == {'audio':9, 'guidance':3}
    return audio.digest.hexdigest()


if __name__ == '__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise ValueError('run with assertions and an OpenSSL path')
    with identity(Path(sys.argv[1])) as creds:
        baseline = run(creds, False)
        assert run(creds, True) == baseline
        print('before first vs incomplete: 2 sessions, 3 focus rejoins each, 3/9/3 ACK, PCM', baseline)
