"""Reconcile the existing AAC, H.264, PCM, mixer and guest timing proofs."""
import json

from check89_chain import verify as chain
from check92_packets import confirm, original
from check92_video_report import verify, ROOT, OUT, read
from oasis64_stages import ROW


def monitor(tag):
    # Run after check89_chain verified every input and output call against
    # the driver, the actual DMA period and the complete PCM byte digests.
    # The first pilot landmark is 61 driver frames into the nominal block.
    # Never infer a bus position for a missing cross-correlation marker.
    edges = read(ROOT/tag/'closed89.json')['saf']['edges']
    data = read(OUT/f'{tag}-bus.json')
    gain = read(OUT/f'{tag}-gain.json')
    calls = []
    cursor = 0
    for before,after in zip(edges[::2],edges[1::2],strict=True):
        size = after[14]
        assert size%4==0 and before[1]==1 and after[1]==0
        end = cursor+size//4
        calls.append((cursor,end,before,after))
        cursor = end
    assert cursor*4==(ROOT/tag/'pilot44100.pcm').stat().st_size
    results = []
    for n in (0,35,37):
        start = data['driver']['positions'][n][0]-61
        spans = [dict(offset=a-start,frames=b-a,entry=u[9:12],exit=v[9:12],
                      peak_in=v[16],peak_out=v[19])
                 for a,b,u,v in calls if b>start and a<start+882]
        assert spans and spans[0]['offset']<=0 and spans[-1]['offset']+spans[-1]['frames']>=882
        aligned = [x for x in gain['results'] if x['block']==n]
        assert len(aligned)<=1
        results.append(dict(block=n,bus=data['bus']['positions'][n],calls=spans,
                            aligned=aligned[0] if aligned else None))
    return results


def rejoin(tag):
    result = verify(tag)
    confirm(original(tag))
    proof = chain(tag)
    assert proof == read(OUT/f'{tag}-chain.json')
    assert proof['digest']==result['digest']
    result['dry'] = proof['full_to_empty']
    result['weak'] = proof['linked']
    result['windows'] = monitor(tag)
    marks = [(m[2],m[1]) for m in ROW.iter_unpack((ROOT/tag/'stages64.bin').read_bytes())
             if m[2] in (74,78,79,11) and m[3]==4 and m[6]==36]
    assert [kind for kind,tick in marks] == [74,78,79,11]
    result['au36'] = dict(zip(('queue','wake','done','owner'),(tick for _,tick in marks),strict=True))
    return result


def summary():
    prefix='mtls89p92videoPending'
    rejected=prefix+'Gap1'
    a,b = original(rejected), original('mtls89p901')
    assert len(a)==42 and all(x!=y for x,y in zip(a,b,strict=True))
    try:
        confirm(a)
    except ValueError:
        pass
    else:
        raise ValueError('input rejection lost')
    runs = [rejoin(prefix+s) for s in ('3','Prime2','Gap2','4')]
    assert len({r['host92']['i420'] for r in runs}) == 1
    return dict(tick_hz=32768,rejected=dict(tag=rejected,changed_packets=42),runs=runs)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    print(json.dumps(summary(),indent=2,allow_nan=False))
