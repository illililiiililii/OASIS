"""Classify discarded host samples without substituting the replay for the capture."""
from hashlib import sha256
import json
import wave

from check150_audit import ROOT, PREFIX, ROW, inspect
from check104_signal import tone
from gd13my_guest_audio import GuestAudioOutput, GuestAudioSettings, OmapSdMa, GUIDANCE_DEVICE, Pcm


def run():
    if not __debug__:
        raise ValueError('diagnose original failure only')
    folder = ROOT/(PREFIX+'Lead1')
    d = json.loads((folder/'closed89.json').read_bytes())
    assert d['variant136'] == 'Lead' and d['renderer']['physical'] is False
    sink = d['capture']
    lost = sink['reset_discard_bytes']
    assert lost == 9056 and sink['dma_periods'] == [4160, 47840, 0]
    try:
        inspect('1', 'Lead')
    except AssertionError as error:
        tb = error.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        assert tb.tb_frame.f_code.co_name == 'check_periods'
    else:
        raise AssertionError('original recording must still fail')
    bus = (folder/'bus44100.pcm').read_bytes()
    assert sha256(bus).hexdigest() == d['bus']['sha256']
    with wave.open(str(folder/'synthetic.wav')) as wav:
        assert wav.getparams()[:3] == (2, 2, 48000)
        file_bytes = wav.readframes(wav.getnframes())
    model = GuestAudioOutput(None, GuestAudioSettings(volume=.25, source='dma',
                             capture_only=True, exact_capture=True))
    model.open_stream(1, GUIDANCE_DEVICE, Pcm(44100, 2), 16)
    dest = OmapSdMa.MCBSP_GUIDANCE
    played = bytearray()
    at = start = 0
    parts = []
    for event in d['bus']['events']:
        if event[1] is None:
            model.abort_mcbsp(dest)
            parts.append((at-start)//4)
            start = at
        else:
            size = 4*event[5]
            assert size == 8320 and at+size <= len(bus)
            model.push_mcbsp(dest, bus[at:at+size])
            at += size
            while (block := model.take_block()) is not None:
                played.extend(block)
    assert parts+[(at-start)//4] == sink['dma_periods'] and at == len(bus)
    assert len(played) == 4*sum(n*160//147 for n in parts) == len(file_bytes)+lost
    assert len(file_bytes) == sink['source_span_frames']*4
    trace = (folder/'stages64.bin').read_bytes()
    assert sha256(trace).hexdigest() == d['stage_sha']
    sent = [t for _, t, op, ch, a, b, _, _ in ROW.iter_unpack(trace)
            if (op, ch, a, b) == (73, 4, 0, 3840)]
    assert len(sent) == 34 and len(d['surfaces']) == 30
    ref = json.loads((ROOT/(PREFIX+'Ten1')/'closed89.json').read_bytes())
    for key, col in [('surfaces','sha256'), ('ack','h264_sha256')]:
        assert [s[col] for s in d[key]] == [s[col] for s in ref[key]]
    return dict(physical=False, synthetic=True, passed=False, failed='reset_discard_bytes',
                discarded_bytes=lost, recorded_bytes=len(file_bytes), reference_bytes=len(played),
                periods=sink['dma_periods'], matched_prefix=played[:len(file_bytes)] == file_bytes,
                silent_suffix=not any(played[len(file_bytes):]), writes=len(sent), displayed=30,
                signal=tone(file_bytes, 48000), dma=tone(bus, 44100))


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
