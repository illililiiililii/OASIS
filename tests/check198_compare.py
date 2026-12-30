"""Compare like-for-like credit and PCM outcomes without scoring a partial ACK as playback."""
from hashlib import sha256
import json
from pathlib import Path
from check193_long import signal


DOC=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis91'


def read(name):
    return json.loads((DOC/(name+'.json')).read_bytes())


def compare():
    fixed=read('packet195')
    runs=read('matrix196-36')['session']
    assert len(runs)==8
    for prior,current,q in zip(fixed['beforeAckGuard'],fixed['afterAckGuard'],runs,strict=True):
        for ref in (prior,current):
            assert ref['motion']==q['video']==36 and ref['size']==q['size']
            assert ref['count']==ref['acks']==q['count']
        assert q['all_ack_after_output'] and not q['denied_once']
        assert q['blocks']==q['last_credit'][2] and q['last_held']<35
        _,samples=signal([q['size']]*q['count'])
        assert len(samples)==q['bytes'] and sha256(samples).hexdigest()==q['sha256']
    for row,q in zip(read('long193-before')['session'],read('fragment196')['session'][:2],strict=True):
        assert row['video']==row['video_ack']==row['distinct']==q['video']==42
        assert [q['size']]*q['count']==row['sizes'] and not q['denied_once']
        _,samples=signal(row['sizes'])
        assert len(samples)==q['bytes'] and sha256(samples).hexdigest()==q['sha256']
        assert sha256(samples+bytes(-len(samples)%3840)).hexdigest()==row['reference']
    print('same 36 frames, exact cases',sum(t['exact'] for t in fixed['beforeAckGuard']),
          sum(t['exact'] for t in fixed['afterAckGuard']),len(runs))
    print('same 42 frames, full unpadded audio verified for both long cases')


if __name__=='__main__':
    if not __debug__:raise ValueError('enabled checks required')
    compare()
