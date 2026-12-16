"""Offline rejection filter for retained-RB .061 installs. Never places files."""
import argparse
import json
from pathlib import Path
from struct import iter_unpack

from audit_gd13my_oem_app import app_files, bound_snapshot, fat32_inventory, verify_raw_chains
from av10_gate import PAIR, ROOT, STOCK_PIN, digest
from av10_keep import LAB, OEM, TARGET, load
from av11_preflight import RETURN_PIN


def runs(entries):
    span = 0
    for occupied in entries:
        if occupied:
            if span:
                yield span
            span = 0
        else:
            span += 1
    if span:
        yield span


def run_floor(extents, reserve):
    # To break all runs of size k, occupy every kth position in each
    # extent. Disjoint groups of k give the matching lower bound.
    lo, hi = 0, max(extents) + 1
    while hi - lo > 1:
        k = (lo + hi) // 2
        if sum(span // k for span in extents) > reserve:
            lo = k
        else:
            hi = k
    return lo


def screen(extents, files, reserve=0):
    if not files or not extents or min(files) <= 0 or min(extents) <= 0 or reserve < 0:
        raise ValueError("Invalid cluster counts")
    # Worst case one extra directory cluster for each new entry and one
    # for the marker, for the short fixed paths below. Ignore reclaimed space.
    charge = sum(files) + len(files) + 2
    free = sum(extents)
    largest = max(extents)
    guaranteed = run_floor(extents, reserve)
    return dict(free=free, runs=len(extents), largest=largest, reserve=reserve,
                charged=charge, data_and_directory_room=free - reserve >= charge,
                largest_member=max(files), guaranteed_run_floor=guaranteed,
                reject=(free - reserve < charge or guaranteed < max(files)))


def assess(media, disk, restored):
    journals = [LAB/name/"writes.bin" for name in
                ("keep-prepared", "keep-applied", "cold11", "four-prepared",
                 "four-applied", "coldfour")] if restored else []
    source = bound_snapshot(media, disk, OEM/"GD13MY", journals,
                            RETURN_PIN if restored else STOCK_PIN)
    return assess_pair(source, load(ROOT/"archive"), PAIR)


def allocation_window(extents, old, sizes, reserve, *, cap=393216):
    """Pinned .061 PC observation only. Never infer a physical partition limit.

    Model the observed OEM delete of the same pathname immediately before
    create, charging one directory cluster per entry plus two markers.
    No credit for files outside the observed window (caller must refuse them).
    """
    if cap < 3 or reserve < 0 or any(n<0 for n in old.values()):
        raise ValueError("Invalid allocation window")
    room=sum(extents)-reserve-2
    low=room
    limiting=None
    first=None
    for path,n in sizes.items():
        if n<=0:
            raise ValueError("Invalid file size")
        room+=old.get(path,0)-n-1
        if room<low:
            limiting=path
            low=room
        if room<0 and first is None:
            first=path
    return dict(end_exclusive=cap, free=sum(extents), minimum_remaining=low,
                limiting_member=limiting, first_overrun=first, reject=low<0)


def assess_pair(source, pair, pins):
    volume = source.volume
    if volume[13] != 1 or tuple(map(digest, pair)) != pins:
        raise ValueError("Wrong cluster size or archive")
    sizes = {}
    for path, data in app_files(*pair):
        name = path.replace(chr(92), "/").split("/")[-1]
        if len(name.encode("utf-16le")) > 13 * 14 * 2:
            raise ValueError("Directory entry outside allowance")
        sizes[path.casefold()] = (len(data) + 511) // 512
    if TARGET in sizes or len(sizes) != 122:
        raise ValueError("Wrong retained set")
    meta = fat32_inventory(volume, 2048)
    count = meta["data_clusters"]
    offset = (meta["fat_copy_lbas"][0] - 2048) * 512 + 8
    entries = iter_unpack("<I", memoryview(volume)[offset:offset + count * 4])
    spans = list(runs(value & 0xfffffff for value, in entries))
    if sum(spans) != count - verify_raw_chains(volume, count):
        raise ValueError("Different free cluster counts")
    if count!=512000 or offset!=3072*512+8:
        raise ValueError("Unsupported .061 allocation model")
    cap=393216
    window=list(runs(value & 0xfffffff for value, in
                     iter_unpack("<I",memoryview(volume)[offset:offset+(cap-2)*4])))
    # Without the original file-sector map a cluster above the observed
    # wrap point cannot safely be credited to a replacement.
    outside=count-(cap-2)-(sum(spans)-sum(window))
    old={p.casefold():(len(b)+511)//512 for p,b in app_files(*source.payloads)}
    conditions=[]
    for n in (0, 1, 4, 16, 8192, 16384, 32768):
        row=screen(spans,list(sizes.values()),n)
        plan=allocation_window(window,old,sizes,n,cap=cap)
        plan["reserve_32mib"]=plan["minimum_remaining"]>=65536
        row.update(window=plan, occupied_outside=outside,
                   reject=row["reject"] or bool(outside) or plan["reject"] or not plan["reserve_32mib"])
        conditions.append(row)
    return dict(binding=source.binding_sha256, member=max(sizes, key=sizes.get),
                conditions=conditions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("media", type=Path)
    parser.add_argument("disk", type=Path)
    parser.add_argument("--require", choices=("initial", "restored"),
                        help="reject a named lab state without minimum free space and extent")
    parser.add_argument("--reserve", type=int, choices=(0, 1, 4, 16, 8192, 16384, 32768))
    args = parser.parse_args()
    if bool(args.require) != (args.reserve is not None):
        parser.error("specify both --require and --reserve")
    if args.require:
        result = assess(args.media, args.disk, args.require == "restored")
        row = next(r for r in result["conditions"] if r["reserve"] == args.reserve)
        print(json.dumps(dict(binding=result["binding"], condition=row), indent=2))
        if row["reject"]:
            raise SystemExit(2)
    else:
        print(json.dumps([assess(args.media, args.disk, v) for v in (False, True)], indent=2))
