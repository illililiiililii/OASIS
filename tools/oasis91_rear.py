"""Pinned .061 enhanced RBMedia candidate. Byte buffers only, no installer or device I/O."""
from hashlib import sha256
from struct import unpack_from, pack_into

from oasis89_hot import SOURCE89, reorder, index_layout


MEDIA95 = '01d6e604e73f93543a7286a36a97f2db03e144c0761a2f60da23e9c70f8b2ba7'
# Freeze the reviewed rear, startup and AM -> DMB working set. Product builds
# must never learn a new order from a local trace or a user's activity.
PRIORITY = (
    178, 177, 674,
    391, 38, 24, 163, 156, 34, 170, 129, 130, 131, 132, 133, 134, 505, 135, 136,
    137, 138, 139, 141, 4, 160, 120, 122, 121, 161, 474, 399, 91, 92, 103, 390,
    87, 97, 90, 144, 86, 481, 513, 530, 76, 84, 81, 382, 496, 495, 492, 493,
    490, 491, 494, 31, 37, 28, 32, 553, 556, 559, 562, 565, 568, 552, 555, 558,
    561, 564, 567, 544, 386, 384, 381, 383, 596,
    589, 29, 33, 167, 123, 64, 497, 80, 117, 528,
)


def candidate(data):
    if len(PRIORITY) != 86 or len(set(PRIORITY)) != 86:
        raise ValueError('unexpected working set')
    result = reorder(data, SOURCE89, prefix=PRIORITY)
    if sha256(result).hexdigest() != MEDIA95:
        raise ValueError('unreviewed media layout')
    return result


def original(data):
    """Invert the physical permutation in memory for an exact round-trip check."""
    if sha256(data).hexdigest() != MEDIA95:
        raise ValueError('expected the reviewed media candidate')
    index, count, start, _ = index_layout(data)
    out = bytearray(data[:start])
    if count != 675:
        raise ValueError('unexpected record count')
    for record in range(count):
        slot = index + 20 * record + 16
        pos = start + unpack_from('<I', data, slot)[0]
        size = 7 + unpack_from('<I', data, pos + 3)[0]
        if data[pos:pos+3] != b'RC\x01' or pos + size > len(data):
            raise ValueError('invalid record boundary')
        pack_into('<I', out, slot, len(out) - start)
        out.extend(data[pos:pos + size])
    if sha256(out).hexdigest() != SOURCE89:
        raise ValueError('original could not be reconstructed')
    return bytes(out)
