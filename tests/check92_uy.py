"""Independent scalar UYVY byte oracle and real CE scanout comparisons."""
from hashlib import sha256
import json
import sys
import av

from check92_packets import confirm, encoded_packets, THREADS


def reference():
    from verify_ce_vid1_matrix import decoder, planar_bytes
    from pc92_color import uyvy, uyvy_desktop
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
        assert len(packet)==768000 and packet==uyvy(raw)==uyvy_desktop(raw)
        source.update(raw)
        output.update(packet)
    assert not codec.decode(None)
    return dict(frames=len(encoded),i420=source.hexdigest(),uyvy=output.hexdigest())


def compare(tag):
    from check92_rejoin import rejoin, ROOT, read
    prefix='mtls89p92videoPending'
    direct=tag.startswith(prefix+'Direct')
    drain=tag.startswith(prefix+'Drain')
    if not tag.isalnum() or not (drain or direct or tag.startswith(prefix+'UY')):
        raise ValueError('new PC test required')
    expected=reference()
    combined=tag.startswith(prefix+'DrainPairRowsCombined')
    page=combined or tag.startswith(prefix+'DrainPairPage')
    rows=tag.startswith(prefix+'DrainPairRows')
    paired=page or rows or tag.startswith(prefix+'DirectPair')
    base=prefix+('DrainPair2' if paired else 'Sync1' if direct else '4')
    assert read(ROOT/base/'closed89.json')['kind']==('drain92' if paired else 'wire' if direct else 'retire')
    if rows:
        from build92_rows import ROWS
        trial=read(ROOT/tag/'closed89.json')
        assert trial['rows92']==ROWS and ('page92' in trial)==combined
        if combined:
            from entry92_pc import PIN as entry_pin
            assert trial['entry92']==entry_pin and 'entry92' not in read(ROOT/base/'closed89.json')
            if tag.startswith(prefix+'DrainPairRowsCombinedSources'):
                assert trial['source92']['installed']==sorted(
                    ['I2cBus']*2+['EmptyMcSpi']*2+['CameraIsp','ReadOnlyHsMmc']+['SdMaIrq']*4)
                assert set(trial['source92']['routed'])<=set((56,57,65,66,24,83,86,94,12,13,14,15))
                assert trial['source92']['routed']
                if tag.startswith(prefix+'DrainPairRowsCombinedSourcesFast'):
                    if tag.startswith(prefix+'DrainPairRowsCombinedSourcesFastBus'):
                        assert trial['drain_periods92']==4
                    else:
                        assert 'drain_periods92' not in trial
                    assert 2<=trial['preferred92']<=4 and 'preferred92' not in read(ROOT/base/'closed89.json')
                else:
                    assert 'preferred92' not in trial
            else:
                assert 'source92' not in trial
        else:
            assert 'entry92' not in trial
        assert 'rows92' not in read(ROOT/base/'closed89.json')
    if page:
        from page92_pc import PIN
        assert read(ROOT/tag/'closed89.json')['page92']==PIN
        assert 'page92' not in read(ROOT/base/'closed89.json')
    if paired:
        for trial in (base,tag):
            assert read(ROOT/trial/'closed89.json')['resume_input92']==dict(first=32,second=10)
    previous=rejoin(base)
    current=rejoin(tag)
    device=current['host92']
    assert previous['host92']['i420']==device['i420']==expected['i420']
    if paired:
        assert previous['host92']['uyvy']==expected['uyvy']
        assert previous['host92']['converted']==42 and not previous['host92']['arm_fallback']
    assert device['uyvy']==expected['uyvy']
    assert device['backend']=='UYVY' and device['converted']==expected['frames']==42
    assert not device['arm_fallback']
    assert read(ROOT/tag/'closed89.json')['kind']==('drain92' if drain else 'uydirect92' if direct else 'uy92')
    for key in (base,tag):
        log=(ROOT/key/'test.serial.log').read_bytes()
        assert log.count(b'one-slot GDI video worker started')==int(not paired and not direct and not (drain and key==tag))
    trace=(ROOT/tag/'test.serial.log').read_bytes()
    assert b'DirectDraw UYVY output presented.' in trace
    assert b'FF10: closed' in trace and b'FF10: GDI fallback' not in trace
    return dict(expected=expected,previous=previous,current=current)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('checks required')
    report=compare(sys.argv[1]) if len(sys.argv)>1 else reference()
    print(json.dumps(report,allow_nan=False,indent=2))
