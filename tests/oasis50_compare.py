"""Run with tools on PYTHONPATH. No live hardware. Synthetic stereo only."""
import sys
from pathlib import Path
from time import perf_counter
import av
from array import array
from math import sin,pi
from oasis50_fixed import Fixed
from oasis50_audio import Wire


def packets():
    enc=av.CodecContext.create('aac','w')
    enc.sample_rate=48000
    enc.layout='stereo'
    enc.format='fltp'
    enc.bit_rate=192000
    enc.open()
    for i in range(32):
        frame=av.AudioFrame('fltp','stereo',1024)
        for plane,hz in zip(frame.planes,(441,885)):
            plane.update(array('f',(.35*sin(2*pi*hz*(i*1024+j)/48000) for j in range(1024))))
        frame.sample_rate=48000
        yield from enc.encode(frame)
    yield from enc.encode(None)


def wrap(au):
    n=len(au)+7
    return bytes([255,241,76,128|(n>>11),(n>>3)&255,((n&7)<<5)|31,252])+au


def main(path):
    data=bytes.fromhex('04090002000000041122040a00023344030b000155')
    for i in range(len(data)+1):
        w=Wire()
        w.feed(data[:i])
        w.feed(data[i:])
        assert not w.failed and w.counts=={4:1,3:1}
    w.feed(bytes(4))
    assert w.failed
    from oasis50_dll import Library
    arm=Library(path) if path.suffix=='.dll' else Fixed(path)
    asc=bytes.fromhex('1190')
    assert arm.start(b'\x12\x10')==-1
    aus=[bytes(p) for p in packets()]
    ref=av.CodecContext.create('aac_fixed','r')
    ref.extradata=asc
    expected=[]
    for au in aus:
        frame,=ref.decode(av.Packet(au))
        expected.append([v>>16 for pair in zip(*(array('i',bytes(p)) for p in frame.planes)) for v in pair][:2048])
    for adts in (True,False):
        assert arm.start(asc)==0 and arm.start(asc)==-1
        for bad in (b'\xff',wrap(aus[0])[:-1],wrap(aus[0])*2,b'\xff\xf1\x50'+wrap(aus[0])[3:]):
            try:
                arm.decode(bad,True)
            except ValueError:
                pass
            else:
                raise AssertionError('bad framing')
        diffs=[]
        t=perf_counter()
        for au,exp in zip(aus,expected):
            out=arm.decode(wrap(au) if adts else au,adts)
            diffs.extend(abs(a-b) for a,b in zip(array('h',out),exp,strict=True))
        print('ADTS' if adts else 'raw',len(aus),'ms/AU',round((perf_counter()-t)*1000/len(aus),3),
              'max,mean',max(diffs),sum(diffs)/len(diffs),'image,ELF-bss-or-PE-mapped,heap',arm.image,arm.static,arm.peak)
        assert max(diffs)<=1 and arm.stop()==arm.stop()==0
    assert arm.start(asc)==0
    try:
        arm.decode(b'\xff',False)
    except ValueError:
        pass
    else:
        raise AssertionError('bad raw AU')
    assert arm.stop()==0
    if isinstance(arm,Library):
        arm.detach()
        print('commit,remaining',arm.high,arm.committed)


if __name__=='__main__':
    main(Path(sys.argv[1]))
