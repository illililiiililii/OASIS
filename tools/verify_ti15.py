"""Offline TI OMAP3530 codec inventory. Do not run the installer or export SDK data."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from struct import unpack_from
import json
import sys
import tarfile
import zlib

from verify_gd13my_dsp7 import payload

TI = '19d65e71ba0342670cb217e0fa6617263ff68a513e8444a8dfd5f34bd641b24f'
LIB = 'a768014c1d5d2fff8ac1f321fe25ca98b1261062f389788334c85188bb89291c'


def package(raw):
    if sha256(raw).hexdigest() != TI:
        raise ValueError('Not the TI-published 2.01.007 package')
    header = raw.index(b'FILEZL93C97CAB-322B-4C8A-9AB4-0247CC9B6FC1')
    size, packed, start = (int(raw[header+i:header+i+12].split(b'\0')[0])
                           for i in (134,146,172))
    content = zlib.decompress(raw[start:start+packed], -15)
    if len(content) != size:
        raise ValueError('Unexpected archive length')
    with tarfile.open(fileobj=BytesIO(content), mode='r:') as archive:
        return {Path(item.name).name: archive.extractfile(item).read()
                for item in archive if item.isfile()}


def sections(lib):
    if sha256(lib).hexdigest() != LIB or lib[520:522] != b'/0':
        raise ValueError('Not the audited TI COFF archive')
    obj = lib[580:580+int(lib[568:578])]
    magic, count, _, sym, symbols, opt, _, target = unpack_from('<HHIIIHHH', obj)
    if (magic, count, target) != (194,35,153):
        raise ValueError('Unexpected COFF target')
    strings = sym+symbols*18
    for i in range(count):
        p = 22+opt+i*48
        first, index, _, _, size, start = unpack_from('<6I', obj, p)
        name = (obj[p:p+8] if first else obj[strings+index:strings+index+96])
        label = name.split(b'\0')[0].decode('ascii')
        if size and label.startswith(('.text', '.const')):
            yield label, obj[start:start+size]


def fingerprints(segments, library):
    unique = {}
    for base, data in segments.items():
        for i in range(-base%4,len(data)-31,4):
            packet = data[i:i+32]
            if len(set(packet)) >= 9:
                unique[packet] = base+i if packet not in unique else None
    for name, code in sections(library):
        offsets = Counter()
        for i in range(0,len(code)-31,32):
            addr = unique.get(code[i:i+32])
            if addr is not None:
                offsets[addr-i] += 1
        yield dict(section=name, full_blocks=len(code)//32, hits=sum(offsets.values()),
                   largest_common_shift=max(offsets.values(),default=0))


def reference(files):
    import av
    stem='davincieffect_qcif_192kbps'
    ref=files[stem+'_ref.yuv']
    decoded=bytearray()
    with av.open(BytesIO(files[stem+'.264']),format='h264') as stream:
        for frame in stream.decode(video=0):
            if (frame.width,frame.height,frame.format.name)!=(176,144,'yuv420p'):
                raise ValueError('Unexpected TI vector format')
            for plane in frame.planes:
                buf=bytes(plane)
                for pos in range(0,plane.height*plane.line_size,plane.line_size):
                    decoded.extend(buf[pos:pos+plane.width])
    return dict(host='PyAV '+av.__version__,frames=len(decoded)//38016,
                golden=sha256(ref).hexdigest(),decoded=sha256(decoded).hexdigest(),
                equal=ref==decoded)


if __name__=='__main__':
    files=package(Path(sys.argv[1]).read_bytes())
    rom=payload(Path(sys.argv[2]).read_bytes())
    print(json.dumps(dict(package=TI,lib=LIB,vector=reference(files),
                          comparison=list(fingerprints(rom,files['h264vdec_ti.l64P']))),indent=2))
