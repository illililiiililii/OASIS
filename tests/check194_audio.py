"""Check the same two AAC pilots at driver, bus and sink with different renderers."""
from check172_signal import (json,ROOT,TAGS,wave,sha256,event_log,pcm_bytes,samples,converted,levels)


def read(n):
    folder=ROOT/(TAGS[64]+n)
    r=json.loads((folder/'closed89.json').read_bytes())
    sink=r['capture']
    assert not any(sink.get(k,0) for k in ('reset_discard_bytes','queued_bytes','output_errors',
                                            'dropped_source_frames','stock_media_muted','host_muted'))
    pcm=(folder/'pilot44100.pcm').read_bytes()
    bus=(folder/'bus44100.pcm').read_bytes()
    assert r['wave_pcm']==[[44100,len(pcm),sha256(pcm).hexdigest()]]
    assert len(bus)==sink['dma_media_bytes'] and r['bus']['sha256']==sha256(bus).hexdigest()
    periods=sink['dma_periods']
    dma=event_log(r['bus']['events'],periods)
    gain=sink['host_level']*(sink['stock_media_level']/35)
    predicted=b''.join(pcm_bytes(int(i*gain) for i in samples(chunk)) for chunk in converted(bus,periods))
    with wave.open(str(folder/'synthetic.wav'),'rb') as f:
        assert f.getparams()[:3]==(2,2,48000)
        actual=f.readframes(f.getnframes())
    assert predicted==actual
    return dict(trial=n,pilot=r['pilot'],driver=levels(pcm,44100),bus=levels(bus,44100),
                sink=levels(actual,48000),dma=dma['count'],periods=periods,exact_sink=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('enabled checks required')
    pair=[read(n) for n in ('1742','1941')]
    assert pair[0]['pilot']==pair[1]['pilot']
    print(json.dumps(pair,indent=2))
