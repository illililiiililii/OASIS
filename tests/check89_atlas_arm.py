"""Pass actual packed AV blocks to stock .061 ARM uncompress, without recompression."""
from hashlib import sha256
import json
from struct import pack
import zlib

from check89_artsize import make, read, OEM, OFFICIAL, app_files, DOC, xor
from oasis89_atlas import ABS, KEEP, BLOCK, MAX
from oasis27_delta import ZLIB
from oasis53_storage import unpack_arm


def inputs():
    before, after, atlas = make()
    folder = DOC/'oasis89'
    pin = json.loads((folder/'atlas89.json').read_bytes())['delta']
    assert sha256(atlas.data).hexdigest() == pin['pack_sha']
    files = {p.lower(): b for p, b in app_files(*read(OEM/'GD13MY', OFFICIAL))
             if p.lower() == '/shared/zlibce600.dll'}
    assert sha256(files['/shared/zlibce600.dll']).hexdigest() == ZLIB
    return files, before, after, atlas, pin


def test_blocks():
    files, before, after, atlas, pin = inputs()
    blocks = {}
    for ident, (a, length, _, _, first) in atlas.pictures.items():
        for j, lo in enumerate(range(a, a+length, MAX)):
            p, n, op = BLOCK.unpack_from(atlas.data, atlas.index+BLOCK.size*(first+j))
            if op == KEEP:
                continue
            blob = atlas.data[atlas.start+p:atlas.start+p+n]
            hi = min(a+length, lo+MAX)
            raw = after[lo:hi] if op == ABS else xor(after[lo:hi], before[lo:hi])
            assert zlib.decompress(blob) == raw
            if p in blocks:
                assert blocks[p][2:] == (raw, blob)
            else:
                blocks[p] = (ident, lo, raw, blob)
    assert len(blocks) == pin['unique']
    image = pack('<4I', 53, len(blocks), 20, MAX)
    image += b''.join(pack('<5I', i, a, len(b), len(r), zlib.crc32(r))
                      for i, a, r, b in blocks.values())
    image += atlas.data[atlas.start:]
    assert image[16+20*len(blocks):] == b''.join(b for _, _, _, b in blocks.values())
    entries = [(i, a, r) for i, a, r, _ in blocks.values()]
    _, stats = unpack_arm(files, image, entries, timing=True)
    return dict(pack=pin['pack_sha'], zlib=ZLIB, **stats)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('verification requires assertions')
    report = test_blocks()
    print(report)
    with (DOC/'oasis89/atlas89-arm.json').open('x', encoding='utf8', newline='\n') as f:
        json.dump(report, f, indent=2)
        f.write('\n')
