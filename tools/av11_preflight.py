"""Offline .061 data-space stress bound for the two recorded PC starting states."""
import argparse
import json
from pathlib import Path
from audit_gd13my_oem_app import app_files, bound_snapshot, fat32_inventory, verify_raw_chains
from av10_gate import PAIR, ROOT, STOCK_PIN, digest
from av10_keep import OEM, TARGET, load

RETURN_PIN = '856906947b1688ba11ce68764a4842af769947931151747de29bd60e5cf90956'


def budget(free, lengths, withheld):
    if free < 0 or not 0 <= withheld <= free or not lengths or min(lengths) < 0:
        raise ValueError('Invalid budget')
    # Keep all existing files charged, include one cluster for the OEM marker.
    # Do not claim a bound for directory growth, bad media or runtime scratch.
    required = 1 + sum((b + 511)//512 for b in lengths)
    balance = free - withheld - required
    return dict(free=free, withheld=withheld, charged=required, balance=balance,
                data_only_fits=balance >= 0)


def assess(media, disk, journals):
    if len(journals) not in (0, 6):
        raise ValueError('Only recorded clean starts are supported')
    stock = bound_snapshot(media, disk, OEM/'GD13MY', journals,
                           RETURN_PIN if journals else STOCK_PIN)
    vol = stock.volume
    if vol[13] != 1:
        raise ValueError('Unsupported cluster size')
    count = fat32_inventory(vol, 2048)['data_clusters']
    free = count - verify_raw_chains(vol, count)
    pair = load(ROOT/'archive')
    if tuple(map(digest, pair)) != PAIR:
        raise ValueError('Unrecognized test archive')
    files = {p.casefold():len(data) for p,data in app_files(*pair)}
    if TARGET in files or len(files) != 122:
        raise ValueError('Requires pinned RB omission')
    sizes = tuple(files.values())
    base = budget(free, sizes, 0)
    limits = {0, 8192, 16384, 32768, base['balance'], base['balance'] + 1}
    return dict(binding=stock.binding_sha256, cluster_bytes=512, members=len(files),
                payload_bytes=sum(sizes), observed_free=free,
                stress=[budget(free, sizes, n) for n in sorted(limits) if 0 <= n <= free])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('media', type=Path)
    p.add_argument('disk', type=Path)
    p.add_argument('journals', nargs='*', type=Path)
    args = p.parse_args()
    result = assess(args.media, args.disk, args.journals)
    print(json.dumps(result, indent=2))
    if not result['stress'][0]['data_only_fits']:
        raise SystemExit(2)
