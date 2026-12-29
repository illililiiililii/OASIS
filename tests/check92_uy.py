"""Independent scalar UYVY byte oracle and real CE scanout comparisons."""
from hashlib import sha256
import json
import sys
import av

from check92_packets import confirm, encoded_packets, THREADS


def reference():
    from verify_ce_vid1_matrix import decoder, planar_bytes
    from pc92_color import uyvy
    encoded=list(encoded_packets(THREADS))
    confirm([(len(a),sha256(a).hexdigest()) for a in encoded])
    codec=decoder()
    source,output=sha256(),sha256()
    for data in encoded:
        frame,=codec.decode(av.Packet(data))
        assert not frame.is_corrupt and (frame.width,frame.height)==(800,480)
        raw=planar_bytes(frame)
        packet=bytearray(768000)
        packet[1::2]=raw[:384000]
        for y in range(480):
            j=384000+400*(y//2)
            a,b=y*1600,y*1600+1600
            packet[a:b:4]=raw[j:j+400]
            packet[a+2:b:4]=raw[j+96000:j+96400]
        assert len(packet)==768000 and packet==uyvy(raw)
        source.update(raw)
        output.update(packet)
    assert not codec.decode(None)
    return dict(frames=len(encoded),i420=source.hexdigest(),uyvy=output.hexdigest())


def compare(tag):
    from check92_rejoin import rejoin, ROOT, read
    if not tag.isalnum() or not tag.startswith('mtls89p92videoPendingUY'):
        raise ValueError('new PC test required')
    expected=reference()
    previous=rejoin('mtls89p92videoPending4')
    current=rejoin(tag)
    device=current['host92']
    assert previous['host92']['i420']==device['i420']==expected['i420']
    assert device['uyvy']==expected['uyvy']
    assert device['backend']=='UYVY' and device['converted']==expected['frames']==42
    assert not device['arm_fallback']
    assert read(ROOT/tag/'closed89.json')['kind']=='uy92'
    trace=(ROOT/tag/'test.serial.log').read_bytes()
    assert b'DirectDraw UYVY output presented.' in trace
    assert b'FF10: closed' in trace and b'FF10: GDI fallback' not in trace
    return dict(expected=expected,previous=previous,current=current)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    report=compare(sys.argv[1]) if len(sys.argv)>1 else reference()
    print(json.dumps(report,allow_nan=False,indent=2))
