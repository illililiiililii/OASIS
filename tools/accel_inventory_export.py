"""Publish metadata only from a local stock acceleration scan."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re

from accel_inventory import SELECT, TERMS


def export(private, out):
    scan = json.loads((private/'symbols.json').read_bytes())
    rows = scan['modules']
    maps = json.loads((private/'map.json').read_bytes())
    by_name = {Path(p).name.lower(): v for p, v in rows.items()}
    out.mkdir(parents=True, exist_ok=True)
    with (out/'inventory.tsv').open('w', encoding='utf8', newline='') as f, (
            out/'inventory-api.tsv').open('w', encoding='utf8', newline='') as g:
        files = csv.writer(f, delimiter='\t', lineterminator='\n')
        apis = csv.writer(g, delimiter='\t', lineterminator='\n')
        files.writerow('path bytes sha256 toc base imports exports strings arm_bl_candidates libraries'.split())
        apis.writerow('caller library api iat_rva literal_rva_candidates direct_bl_candidates'.split())
        for p, v in sorted(rows.items()):
            if 'error' in v:
                raise ValueError(p)
            libraries = Counter(lib for lib, name in v['imports'].values())
            files.writerow([p, v['size'], v['sha256'], v['toc'] or '-', hex(v['base']), len(v['imports']),
                            len(v['exports']), v['strings'], len(v['bl']),
                            ','.join(f'{lib}={n}' for lib, n in sorted(libraries.items())) or '-'])
            for ptr, (lib, name) in v['imports'].items():
                if isinstance(name, int):
                    table = by_name.get(lib.lower(), {}).get('exports', {})
                    name = table.get(str(name), [0, ''])[1] or '#' + str(name)
                if not (TERMS.search(lib + '!' + name) or SELECT.search(name)
                        or re.search(r'lib(?:mmcodec|video|dmb|usb|cdp|ipod|aux|sound)', lib, re.I)):
                    continue
                thunks = {int(t) for t, i in v['thunks'].items() if i == int(ptr)}
                sites = {i for i, target in v['bl'] if target in thunks}
                apis.writerow([p, lib, name, hex(int(ptr)),
                               ','.join(map(hex, sorted(thunks))), ','.join(map(hex, sorted(sites))) or '-'])
        for row in maps:
            if row['path'] not in rows:
                files.writerow([row['path'], row['size'], row['sha256']] + ['-']*7)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('private', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    export(args.private, args.out)
