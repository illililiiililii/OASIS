"""Read-only replay of virtual DMA and actual WAV. Keep the 2235 rejection unchanged."""
from pathlib import Path
import sys
import json
import wave
from hashlib import sha256
from types import SimpleNamespace
from gd13my_guest_audio import GuestAudioOutput,GuestAudioSettings,OmapSdMa

PINS={
    '2225':('029d91a1c6da5f7b9ecfe21b6dff29288f943c84d74410163979b7b40590e5a8',
            '67cf33e62c9baa8e2004b06434992129a32c77c12f7a11c0f9d20f6c0a0ad9ed'),
    '2235':('b7cd4c4abe9111c7681f79f994f6cb3c45ceb50760dc979863e21c00aa56186d',
            'b3acb39bd64f4da7e20555e7bc396b7ac629913f7387d8db1dceda6cfa4f299d')}


def read(tag):
    root=Path(__file__).resolve().parents[2]/'Workspace/astra62'/('mtls89renderTuner137'+tag)
    if not __debug__ or tag not in PINS or root.resolve(strict=True)!=root:raise ValueError('fixed tuner runs only')
    raw=(root/'closed89.json').read_bytes()
    out=root/'synthetic.wav'
    assert (sha256(raw).hexdigest(),sha256(out.read_bytes()).hexdigest())==PINS[tag]
    s=json.loads(raw)
    bus=(root/'bus44100.pcm').read_bytes()
    assert sha256(bus).hexdigest()==s['bus']['sha256']
    assert len(bus)==s['capture']['dma_media_bytes']==s['capture']['guest_bytes']
    assert s['navi']['same_session'] and s['video']==len(s['ack'])==42 and s['goodbye']
    with wave.open(str(out)) as f:
        assert (f.getnchannels(),f.getsampwidth(),f.getframerate())==(2,2,48000)
        samples=f.readframes(f.getnframes())
        assert len(samples)==4*s['capture']['source_span_frames']
    return s,bus,samples


def replay(s,bus,delayed=None):
    # Deterministic scheduler: keep only the specified final DMA period pending.
    sink=GuestAudioOutput(None,GuestAudioSettings(volume=.25,source='dma',capture_only=True,exact_capture=True))
    sink.attach(SimpleNamespace(dma=SimpleNamespace()),32768)
    dst=OmapSdMa.MCBSP_TX
    capture=bytearray()
    cursor=0
    resets=[]
    rows=s['bus']['events']
    for n,event in enumerate(rows):
        if event[1] is None:
            last=rows[n-1]
            pending=bytes(sink.streams[0].queue)
            resets.append(dict(id=n,ticks_after_dma=event[0]-last[0],pending=len(pending),
                               nonzero=sum(bool(x) for x in pending),dma_nonzero=any(buf)))
            sink.abort_mcbsp(dst)
            continue
        size=event[5]*4
        buf=bus[cursor:cursor+size]
        assert len(buf)==size==8320
        cursor+=size
        sink.push_mcbsp(dst,buf)
        if n+1!=delayed:
            while (block:=sink.take_block()) is not None:capture.extend(block)
    assert cursor==len(bus) and not any(stream.queue for stream in sink.streams.values())
    return bytes(capture),resets,sink.stats


def audit(tag):
    s,bus,samples=read(tag)
    full,marks,stats=replay(s,bus)
    control=s['capture']
    cases=[]
    for idx in [None]+[m['id'] for m in marks]:
        output,resets,counts=replay(s,bus,idx)
        exact=output==samples
        counted=all(counts[k]==control[k] for k in ('reset_discard_bytes','source_span_frames',
                    'peak_stream_bytes','partial_blocks','guest_bytes','guest_buffers','dropped_source_frames'))
        if exact and counted:
            cases.append(dict(delay=idx,resets=resets))
    assert len(cases)==1 and (cases[0]['delay'] is None)==(tag=='2225'),cases
    assert len(full)-len(samples)==control['reset_discard_bytes']
    return dict(tag=tag,pins=PINS[tag],matched=cases[0],full_bytes=len(full),captured_bytes=len(samples),
                discarded=control['reset_discard_bytes'],full_hash=sha256(full).hexdigest(),
                session=True,acks=len(s['ack']),physical=False,release=False)


if __name__=='__main__':
    if sys.argv[1:]:raise ValueError('archived trials only')
    print(json.dumps([audit(tag) for tag in PINS],indent=2))
