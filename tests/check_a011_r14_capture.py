"""PC-only exact WAV capture for completed, single-media DMA periods in trial 2238."""
import json
from hashlib import sha256
import sys
import wave
from check89_guest import Transfers89
from check_a011_controls import R14,R15,TRIALS,TUNER_CAPTURE_R14,TUNER_TIMEOUT_R14,TUNER_CLOCK_R14,receipts
from check_a011_tuner import ROOT,TAG,Notice,main,controls,audit
from check_a011_r14_audio_tail import audit as prior,replay
from gd13my_guest_audio import PcmCapture


class RetiredMedia(Transfers89):
    """A completed DMA half belongs to the recorder before the next guest event.
    Keep reset handling unchanged. No disk I/O or thread waiting in a DMA callback.
    No speaker, multi-source mixer or guest WaveOut path uses this recorder.
    """
    def start(self):
        if (not __debug__ or self.source!='dma' or self.guidance117 or not self.settings.exact_capture
                or not self.settings.capture_only or type(self.output) is not PcmCapture
                or self.output.path.parent not in {ROOT/(TAG+TUNER_CAPTURE_R14),ROOT/(TAG+TRIALS[R15][2])}):
            raise ValueError('single isolated capture only')
        self.retired=[]
        self.remaining_bytes=8<<20

    def push_mcbsp(self,destination,data):
        if destination!=self.destination89() or len(data)!=8320:raise ValueError('unexpected period')
        super().push_mcbsp(destination,data)
        self.commit_half()

    def commit_half(self):
        if set(self.streams)!={0,1} or self.streams[1].queue:
            raise ValueError('unreviewed mixed DMA')
        while (block:=self.take_block()) is not None:
            if len(block)>self.remaining_bytes:raise ValueError('bounded capture full')
            self.retired.append(block)
            self.remaining_bytes-=len(block)

    def close(self):
        if not hasattr(self,'retired'):return
        if self.thread.is_alive() or any(s.queue for s in self.streams.values()):
            raise ValueError('pending capture data')
        self.output.start()
        try:
            for block in self.retired:
                if len(block)>self.output.remaining:raise ValueError('truncated WAV')
                self.output.write(block)
                self.stats['host_blocks']+=1
        finally:
            self.output.close()
        with wave.open(str(self.output.path)) as f:
            assert f.readframes(f.getnframes())==b''.join(self.retired)


def verify(version=R14):
    if version not in (R14,R15):
        raise ValueError('fixed R14/R15 captured media only')
    report=audit(version,retired=version==R14)
    trial=TUNER_CAPTURE_R14 if version==R14 else TRIALS[R15][2]
    root=ROOT/(TAG+trial)
    raw=(root/'closed89.json').read_bytes()
    s=json.loads(raw)
    bus=(root/'bus44100.pcm').read_bytes()
    assert len(bus)==s['capture']['dma_media_bytes']==s['capture']['guest_bytes']
    assert sha256(bus).hexdigest()==s['bus']['sha256']
    complete,resets,stats=replay(s,bus)
    assert all(not r['pending'] for r in resets) and stats['reset_discard_bytes']==0
    with wave.open(str(root/'synthetic.wav')) as f:
        assert (f.getframerate(),f.getsampwidth(),f.getnchannels())==(48000,2,2)
        assert complete==f.readframes(f.getnframes()) and any(complete)
    assert len(complete)==4*s['capture']['source_span_frames']
    assert s['goodbye'] and s['exit_seen'] and s['tls'] and s['stop']=='guest_stopped'
    assert all(c['result']==0 for c in s['wave_submissions'])
    return dict(trial=trial,session=sha256(raw).hexdigest(),report=report,
                dma_bytes=len(bus),pcm_bytes=len(complete),pcm=sha256(complete).hexdigest(),
                resets=resets,physical=False,phone=False,release=False)


def timeout_evidence():
    root=ROOT/(TAG+TUNER_TIMEOUT_R14)
    assert root.resolve(strict=True)==root and not (root/'closed89.json').exists()
    image=sha256((root/'nav-absent-initial-station.png').read_bytes()).hexdigest()
    serial=(root/'test.serial.log').read_bytes()
    assert image=='e46996c95a299c98c51a7601198284b9d41fd192184472b6b1650e24443ef6d5'
    assert sha256(serial).hexdigest()=='b68e4c8b83f212bfe49b4fdf36c1983a3e299d6c66cc7de58e26f05b682e335c'
    assert serial.count(b'I30_HOME enter')==1 and b'I30_HOME radio snapshot received' not in serial
    return dict(trial=TUNER_TIMEOUT_R14,screen=image,radio_received=False,passed=False)


def clock_evidence():
    root=ROOT/(TAG+TUNER_CLOCK_R14)
    assert root.resolve(strict=True)==root and not (root/'closed89.json').exists()
    data=(root/'clock89.json').read_bytes()
    pin=sha256(data).hexdigest()
    assert pin=='9a66e7524af6c17b801ed8ca99caad184e052fa886cd2f1eb89f4af60b9c26ed'
    clock=json.loads(data)
    assert clock['terminal_time_error'] and not clock['discovery']
    assert clock['elapsed_utc_ms']==[[1353,5000]]
    return dict(trial=TUNER_CLOCK_R14,passed=False,pin=pin,clock=clock)


def launch():
    if sys.argv[1:] not in (['--run'],['--audit']) or not __debug__:raise ValueError('explicit PC trial only')
    assert prior('2235')['discarded']==9056
    from check_a011_clock_return import elapsed
    failed=timeout_evidence()
    rejected=clock_evidence()
    if sys.argv[1:]==['--run']:
        tag=TAG+TUNER_CAPTURE_R14
        if (ROOT/tag).exists():raise ValueError('retain capture')
        controls()
        receipts(R14)
        main(tag,'retire','stages',guest=Notice,home=True,renderer=64,
             route170=True,worker194=True,menu_a011=True)
    clock=elapsed(json.loads((ROOT/(TAG+TUNER_CAPTURE_R14)/'clock89.json').read_bytes()))
    print(json.dumps(dict(**verify(),previous_timeout=failed,previous_clock=rejected,clock=clock),
                     indent=2,allow_nan=False))


if __name__=='__main__':launch()
