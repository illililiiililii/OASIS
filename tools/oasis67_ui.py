"""Offline .061 preview only. Transfer eight reviewed BT slots, never a whole donor file."""

from hashlib import sha256

import oasis63_ui as old
from oasis66_av import (
    CALL,
    PHONE,
    SHARED,
    av,
    paint,
    render,
    source_bitmap,
    source_pair,
)
from oasis32_view import Partition

STOCK_BT = "929ca27de2242911f04340515144366224b289766006b94df84caa15c0d811d9"
MEDIA = "71a3aa1d475c0ff8c0f56c34cc7c9ff36ec49c7775a69628a6fc819269515e7f"
BT = "d70d6f183f185a7b8485c5f616074555130a7cc2f5c39043241b3f5e92b670fb"


def adapt(stock, donor, styled):
    if sha256(stock).hexdigest() != STOCK_BT:
        raise ValueError("unexpected BT file")

    def guid(blob, n):
        index = av.base.index_layout(blob)[0] + 20 * n
        return blob[index : index + 16]

    patch = {}
    for n in (*CALL, *SHARED):
        if guid(stock, n) != guid(donor, n):
            raise ValueError("BT slot ownership")
        patch[n] = source_bitmap(styled, n)
    return paint(stock, patch, True)


def chain(fs, path):
    return tuple(fs.fs.get_cluster_chain(fs._get_dir_entry(path).get_cluster()))


def overlay(fs, volume):
    if not __debug__ or not isinstance(volume, Partition) or not volume.allow:
        raise ValueError("PC COW required")
    state = old.overlay(fs, volume)
    old.verify(fs, state)
    media, phone = source_pair()
    enhanced, styled = render(media, phone)
    bt = adapt(fs.readbytes(PHONE), phone, styled)
    result = {}
    for path, after, digest in [(PHONE, bt, BT), (av.base.AV, enhanced, MEDIA)]:
        links = chain(fs, path)
        before = fs.readbytes(path)
        size = fs.fs.bytes_per_cluster
        if (
            len(before) != len(after)
            or sha256(after).hexdigest() != digest
            or size % 512
            or len(set(links)) != len(links)
            or len(links) != (len(before) + size - 1) // size
        ):
            raise ValueError("unreviewed output")
        result[path] = (links, digest)
        count = 0
        for i in range(0, len(after), 512):
            block = after[i : i + 512]
            if before[i : i + 512] == block:
                continue
            j, off = divmod(i, size)
            addr = fs.fs.get_data_cluster_address(links[j]) + off
            volume.seek(addr)
            if volume.read(len(block)) != before[i : i + 512]:
                raise ValueError("sector mismatch")
            volume.seek(addr)
            if volume.write(bytes(block)) != len(block):
                raise IOError("short write")
            count += 1
        print("preview67", path, count, flush=True)
    result[old.NAV] = state[1:]
    return result


def verify(fs, state):
    for name, (links, digest) in state.items():
        if chain(fs, name) != links or sha256(fs.readbytes(name)).hexdigest() != digest:
            raise ValueError("readback mismatch")
