"""Build only the independent scalar bench. The two other PEs are reused bit for bit."""
from pathlib import Path
import json
import sys
from zlib import crc32
from build_gates43 import build, WORK


def rgb_reference(tmp):
    import av
    from build_ce_ffmpeg9 import ce, decoder, planar_bytes
    d=decoder()
    result=[]
    # Per component LUTs and independent little-endian packing. Match the AA
    # RGB565 masks even when the device has no GDI surface open.
    clamp=bytes([min(255,max(0,i)) for i in range(-512,768)])
    for au,_ in ce.stress_frames(30,12,motion=True):
        f,=d.decode(av.Packet(au))
        raw=planar_bytes(f)
        pixels=bytearray(800*480*2)
        for y in range(480):
            for x in range(800):
                index=800*y+x
                c=298*(raw[index]-16)+128
                at=384000+y//2*400+x//2
                u,v=raw[at]-128,raw[at+96000]-128
                red=clamp[512+(c+409*v)//256]
                green=clamp[512+(c-100*u-208*v)//256]
                blue=clamp[512+(c+516*u)//256]
                pixels[2*index]=(green&28)*8+blue//8
                pixels[2*index+1]=(red&248)+green//32
        result.append(crc32(pixels))
    assert len(result)==12
    (tmp/'rgb44.h').write_text('static const unsigned rgb_crc[12]={'+','.join(map(str,result))+'};\n')


if __name__=='__main__':
    if not __debug__:raise ValueError()
    if len(sys.argv)!=2 or not sys.argv[1].isalnum():raise ValueError('fresh build ID')
    root=WORK/'astra44'/sys.argv[1]
    root.mkdir(exist_ok=False)
    result=build('sw_decode_bench',root,bench44=True)
    (root/'abi.json').write_text(json.dumps(result,indent=2)+'\n')
