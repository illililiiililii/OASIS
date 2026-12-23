"""Fixed G4 E4 D4 C4 G3 C4. PC audition, never replace the current CE bank."""

from hashlib import sha256
from pathlib import Path
from struct import pack
from zipfile import ZIP_DEFLATED, ZipFile

from oasis68_listen import RATE, pcm, save
from oasis69_motif import BANK, render_take, vlq

PITCH = (67, 64, 62, 60, 55, 60)
BEATS = (0, 1, 2, 3, 5, 7)


def midi(dark):
    events = []

    def send(t, *msg):
        events.append((t, bytes(msg)))

    send(0, 255, 81, 3, (666667 >> 16), (666667 >> 8) & 255, 666667 & 255)
    for c, (prog, pan, gain, room) in enumerate(
        (
            (0, 64, 110, 45),
            (42, 55, 63 if dark else 47, 44),
            (46, 77, 89, 54),
            (0, 48, 79, 44),
        )
    ):
        send(0, 192 + c, prog)
        for cc, v in ((7, gain), (10, pan), (91, room), (93, 0)):
            send(0, 176 + c, cc, v)

    def note(c, t, key, v, length):
        send(t, 144 + c, key, v)
        send(t + length, 128 + c, key, 40)

    for j, (b, k, v, hold) in enumerate(
        zip(
            BEATS,
            PITCH,
            (63, 57, 53, 59, 48, 55),
            (465, 433, 420, 722, 625, 1030),
            strict=True,
        )
    ):
        note(0, b * 480, k, v, hold)
        if (dark and j in (0, 5)) or (not dark and j in (0, 1, 3, 5)):
            note(2, b * 480, k, 39 if dark else 49, hold)
    # Resolve the welcome's last voicing into C. Leave space around G3.
    beds = (
        [
            (0, 40, (43, 48, 55)),
            (2, 43, (47, 53)),
            (3, 45, (48, 52)),
            (5, 43, (47, 50)),
            (7, 36, (43, 52, 55)),
        ]
        if dark
        else [
            (0, 36, (48, 52)),
            (2, 43, (47, 50)),
            (3, 41, (48, 57)),
            (5, 43, (50,)),
            (7, 36, (48, 52, 55)),
        ]
    )
    for i, (step, bass, chord) in enumerate(beds):
        t = step * 480
        end = beds[i + 1][0] * 480 if i + 1 < len(beds) else 4380
        note(1, t, bass, 43, end - t - 26)
        for j, key in enumerate(chord):
            note(3, t, key, 38 - j * 3, end - t - 44)
    for j in range(16):
        send(3750 + j * 42, 177, 11, 108 - 7 * j)
    track = bytearray()
    last = 0
    for t, msg in sorted(events, key=lambda e: e[0]):
        track += vlq(t - last) + msg
        last = t
    track += vlq(5760 - last) + bytes((255, 47, 0))
    return (
        b"MThd" + pack(">IHHH", 6, 0, 1, 960) + b"MTrk" + pack(">I", len(track)) + track
    )


def main(root, out):
    bank = root / "gs.sf2"
    if sha256(bank.read_bytes()).hexdigest() != BANK:
        raise ValueError("bank")
    (exe,) = root.glob("fs/*/bin/fluidsynth.exe")
    out.mkdir()
    raw = out / "work"
    raw.mkdir()
    tracks = []
    gap = bytes(2 * RATE)
    for i, brand in enumerate(("hyundai-3", "genesis-2")):
        name = brand + "-goodbye"
        mid = raw / (name + ".mid")
        mid.write_bytes(midi(i))
        data = render_take(exe, bank, raw, name, mid)
        original = root / "pairs90" / (brand + "-welcome.wav")
        welcome = pcm(original)
        save(out / original.name, welcome)
        if original.read_bytes() != (out / original.name).read_bytes():
            raise ValueError("welcome")
        save(out / (name + ".wav"), data)
        save(out / (brand + "-pair.wav"), welcome + gap + data)
        tracks.extend([welcome, data])
    save(out / "listen.wav", gap.join(tracks))
    save(out / "goodbye.wav", gap.join(tracks[1::2]))
    with ZipFile(out / "OASIS70.zip", "x", compression=ZIP_DEFLATED) as zipfile:
        for wav in sorted(out.glob("*.wav")):
            zipfile.write(wav, wav.name)


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[2] / "Workspace"
    main(base / "astra69", base / "astra70/six")
