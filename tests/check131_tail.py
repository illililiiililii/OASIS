"""Diagnose a specific failed PC-only capture. Never repair or regrade it."""
from hashlib import sha256
import json
import wave
from check123_blocks import ROOT,CANDIDATE,ROW
from check104_signal import tone,audit
from gd13my_guest_audio import (GuestAudioOutput,GuestAudioSettings,OmapSdMa,
                                 GUIDANCE_DEVICE,Pcm)


def run():
    if not __debug__:raise ValueError('full checks required')
    folder=ROOT/(CANDIDATE+'PrimeScanSerial1')
    d=json.loads((folder/'closed89.json').read_bytes())
    assert d['serial128'] and d['renderer']['physical'] is False
    sink=d['capture']
    lost=sink['reset_discard_bytes']
    assert lost==9056 and sink['dma_periods']==[4160,29120,0]
    try:
        audit('1',waiting=True,present109=True,worker='Worker',guidance117=True,
              refill120=True,deep121=True,commit123=True,prime125=True,scan127=True,serial128=True)
    except AssertionError as exc:
        tb=exc.__traceback__
        while tb.tb_next:tb=tb.tb_next
        assert tb.tb_frame.f_code.co_name=='check_periods'
    else:raise AssertionError('failed capture must remain failed')
    bus=(folder/'bus44100.pcm').read_bytes()
    assert sha256(bus).hexdigest()==d['bus']['sha256']
    with wave.open(str(folder/'synthetic.wav')) as f:
        assert f.getparams()[:3]==(2,2,48000)
        actual=f.readframes(f.getnframes())
    model=GuestAudioOutput(None,GuestAudioSettings(volume=.25,source='dma',
                           capture_only=True,exact_capture=True))
    model.open_stream(1,GUIDANCE_DEVICE,Pcm(44100,2),16)
    played=bytearray()
    at=0
    parts=[]
    origin=0
    for event in d['bus']['events']:
        if event[1] is None:
            model.abort_mcbsp(OmapSdMa.MCBSP_GUIDANCE)
            parts.append((at-origin)//4)
            origin=at
            continue
        n=4*event[5]
        assert n==8320 and at+n<=len(bus)
        model.push_mcbsp(OmapSdMa.MCBSP_GUIDANCE,bus[at:at+n])
        at+=n
        while (block:=model.take_block()) is not None:played.extend(block)
    assert parts+[(at-origin)//4]==sink['dma_periods'] and at==len(bus)
    assert len(played)==4*sum(n*160//147 for n in parts)==len(actual)+lost
    assert played[:len(actual)]==actual and not any(played[len(actual):])
    assert len(actual)==sink['source_span_frames']*4
    trace=(folder/'stages64.bin').read_bytes()
    assert sha256(trace).hexdigest()==d['stage_sha']
    rows=list(ROW.iter_unpack(trace))
    writes=[t for _,t,op,ch,a,b,_,_ in rows if (op,ch,a,b)==(73,4,0,3840)]
    packets=[p for p in d['endpoint']['acked'] if p['channel']==6]
    assert len(writes)==len(packets)==12
    assert all(p['queued'][0]<=t<=p['ack'][0] for p,t in zip(packets,writes,strict=True))
    previous=ROOT/(CANDIDATE+'PrimeScan1')
    ref=json.loads((previous/'closed89.json').read_bytes())
    assert len(d['surfaces'])==30
    for key,col in [('surfaces','sha256'),('ack','h264_sha256')]:
        assert [s[col] for s in d[key]]==[s[col] for s in ref[key]]
    return dict(physical=False,synthetic=True,passed=False,failed='reset_discard_bytes',
                discarded_bytes=lost,retained_bytes=len(actual),reference_pcm_bytes=len(played),
                silent_suffix=True,matched_prefix=True,displayed=30,writes=len(writes),
                signal=tone(actual,48000),dma=tone(bus,44100))


if __name__=='__main__':print(json.dumps(run(),indent=2))
