"""Enhanced .061 COW only. Remove the redundant AA settings item from NMN09."""
from hashlib import sha256
from struct import pack, unpack_from

import oasis62_av
from oasis32_view import Partition

NAV = '/Application/NAVI/nfdNaviGui_lit.gcf'
ORIGINAL = 'badf25b37b67758dc74a0316ed14fe9e2683f0c9527f039c1b04c9b72248be3e'


def other_scene(data):
    shots, _, _, _, start, _ = unpack_from('<4H2I', data, 12)
    pos = start + unpack_from('<I', data, shots + 91*20 + 16)[0]
    if (data[pos:pos+2] != b'ST' or unpack_from('<HI', data, pos+2) != (31, 6911)
            or data[pos+87:pos+115] != 'IDC_SHOT_NMN09'.encode('utf-16-le')
            or unpack_from('<B11x4hI', data, pos+8+6265) != (8, 658, 155, 129, 53, 31)):
        raise ValueError('unrecognized Other scene')
    # Keep both scroll controls (32,33) after the removed standalone button.
    # The padding beyond this shot is not indexed. No other offsets change.
    first, controls, end = pos+8+6265, pos+8+6415, pos+8+6911
    if (unpack_from('<I',data,controls+20)[0] != 32 or
            unpack_from('<I',data,controls+213+20)[0] != 33):
        raise ValueError('missing native controls')
    output = bytearray(data)
    output[pos+2:pos+8] = pack('<HI', 30, 6761)
    output[first:end-150] = data[controls:end]
    return output, {pos//512, first//512, (end-151)//512}


def layout(fs):
    return tuple(fs.fs.get_cluster_chain(fs._get_dir_entry(NAV).get_cluster()))


def overlay(fs, volume):
    if not isinstance(volume, Partition) or not volume.allow or not __debug__:
        raise ValueError('requires a PC overlay')
    original = fs.readbytes(NAV)
    if sha256(original).hexdigest() != ORIGINAL:
        raise ValueError('unexpected .061 navigation resource ' + sha256(original).hexdigest())
    after, sectors = other_scene(original)
    digest = sha256(after).hexdigest()
    if digest != '429290cfce9b65891faa534826ad5a87b6474e0d8a95ee641c1192fdf841ad56':
        raise ValueError('unexpected Other scene output')
    chain = layout(fs)
    for sector in sorted(sectors):
        pos = sector*512
        index, offset = divmod(pos, fs.fs.bytes_per_cluster)
        address = fs.fs.get_data_cluster_address(chain[index]) + offset
        volume.seek(address)
        if volume.read(512) != original[pos:pos+512]:
            raise ValueError('mapping mismatch')
        volume.seek(address)
        if volume.write(bytes(after[pos:pos+512])) != 512:
            raise IOError('short scene write')
    print('Other scene sectors',sorted(sectors),flush=True)
    return oasis62_av.overlay(fs, volume), chain, digest


def verify(fs, state):
    av, chain, digest = state
    oasis62_av.verify(fs, av)
    if layout(fs) != chain or sha256(fs.readbytes(NAV)).hexdigest() != digest:
        raise ValueError('Other scene readback mismatch')
