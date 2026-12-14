"""Necessary condition for a directory-preserving repeat of the observed first-wrap allocation policy."""
from pathlib import Path
import argparse
import json
from pyfatfs.PyFatFS import PyFatFS
from audit_gd13my_oem_app import ARCHIVE_NAMES, app_files
from hashlib import sha256


def verify(stock, archive):
    # Local read-only snapshot. The bound is conditional on this precise input.
    with PyFatFS(str(stock), offset=1048576,read_only=True) as fs:
        table = fs.fs
        def chain(name):
            start = fs._get_dir_entry(name).get_cluster()
            return list(table.get_cluster_chain(start)) if start else []
        old = {p.casefold():chain(p) for p in fs.walk.files('/')}
        barriers = sorted({2, *[c for p in fs.walk.dirs('/') for c in chain(p)]})
        occupied = barriers + [c for seq in old.values() for c in seq]
        assert len(old)==119 and sorted(occupied)==list(range(2,322420))
        for p in fs.walk.files('/'):
            if fs._get_dir_entry(p).filesize >= 70_000_000:
                assert p.casefold()=='/application/av/rbmedia_lit.gcf'
    sizes = {p.casefold().replace(chr(92),'/'):(len(data)+511)//512
             for p,data in app_files(*[(archive/name).read_bytes() for name in ARCHIVE_NAMES])}
    rb = '/application/av/rbmedia_lit.gcf'
    nfd = '/application/navi/nfdnavigui_lit.gcf'
    assert len(sizes)==123 and old.keys()<=sizes.keys() and sizes[rb]==152767
    assert old[rb]==list(range(14812,167579))
    assert sizes[nfd]==96251 and sum(sizes.values())==324644
    cursor,wrap = 322422,393216
    prefix = wrap-cursor
    gaps = [(a+1,b-1) for a,b in zip(barriers,barriers[1:]+[cursor]) if b-a-1>=sizes[rb]]
    assert gaps==[(14380,167578)] and prefix<sizes[rb], (gaps,barriers)
    # The AV gap can also begin a few clusters earlier. Even spending the
    # entire low region can never absorb the NFD overshoot after the wrap.
    assert sizes[nfd]-prefix>14812
    # Every freed low file MUST be consumed or lie outside the target.
    # Even allowing all 432 AV lead-in clusters as exceptions does not suffice.
    low = {p for p,s in old.items() if s and max(s)<14379}
    other = sum(size for p,size in sizes.items() if p not in low|{rb,nfd})
    # Count all possible positive growth, including the full size of the
    # special replacement even if it leaves the prior executable in place.
    excess = sum(max(0,sizes[p]-len(old[p])) if not p.endswith('/ucomh_new.exe')
                 else sizes[p] for p in low)
    assert other+excess<prefix
    return dict(stock_sha256=sha256(stock.read_bytes()).hexdigest(),window=gaps,
                prefix=prefix,without_nfd_upper=other+excess,with_nfd_lower=sizes[nfd]-14812,
                rb_clusters=sizes[rb],nfd_clusters=sizes[nfd])


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Assertions required')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stock',type=Path)
    parser.add_argument('archive',type=Path)
    args=parser.parse_args()
    print(json.dumps(verify(args.stock,args.archive)))
