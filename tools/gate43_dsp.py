"""Independent reference for the first synthetic OASIS 39 DMB picture."""
from hashlib import sha256
from zlib import crc32
import av


def fixture(tmp, large):
    from oasis32_view import lab
    from build_ce_ffmpeg9 import planar_bytes
    ts = lab.BUILD/'gd13my-autonomous-stability/dmb-transport-paced/gd13my-dmb-reference.ts'
    assert sha256(ts.read_bytes()).hexdigest() == '4cdda552e1acac246e3652d255795927bbcbc4d1427fb753a895a48699edbb95'
    with av.open(str(ts)) as c:
        p = next(c.demux(video=0))
        assert p.is_keyframe and 0 < p.size <= 65536
        pic, = av.CodecContext.create('h264', 'r').decode(av.Packet(bytes(p)))
        assert (pic.width, pic.height, pic.format.name) == (352,240,'yuv420p')
        assert pic.key_frame and not pic.is_corrupt
        raw = planar_bytes(pic)
    n = 352*240
    packed = bytearray(n*2)
    packed[1::2] = raw[:n]
    for y in range(240):
        for ch in (0,1):
            i = n + n//4*ch + y//2*176
            j = y*704+2*ch
            packed[j:j+704:4] = raw[i:i+176]
    lines = []
    for name, (au, ref) in [('small',(bytes(p),crc32(packed))), ('large',large)]:
        lines += ['static const uint8_t '+name+'[] = {'+','.join(map(str,au))+'};',
                  '#define '+name+'_input '+hex(crc32(au))+'u',
                  '#define '+name+'_ref '+hex(ref)+'u']
    (tmp/'picture.h').write_text('\n'.join(lines)+'\n')
