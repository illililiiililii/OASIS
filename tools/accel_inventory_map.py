"""Read and hash every checked MAP member; surface executable containers by magic."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re
import struct

from build_gd13my_diska import map_files


def containers(data):
    for match in re.finditer(b'MZ|\x7fELF|B000FF\n', data):
        i = match.start()
        if match[0] == b'MZ':
            if i + 64 > len(data):
                continue
            header = i + struct.unpack_from('<I', data, i + 60)[0]
            if data[header:header+4] != b'PE\0\0':
                continue
            yield i, 'PE'
        elif match[0] == b'\x7fELF':
            yield i, 'ELF'
        else:
            yield i, 'CE BIN'


class Scan:
    def __init__(self, destination):
        self.destination = destination
        self.rows = []

    def makedirs(self, *args, **kwargs):
        pass

    @contextmanager
    def openbin(self, path, mode):
        self.content = bytearray()
        yield self
        digest = sha256(self.content).hexdigest()
        hits = list(containers(self.content))
        if hits:
            # Only to the private workspace; no firmware data belongs in git.
            (self.destination / digest).write_bytes(self.content)
        self.rows.append(dict(path='DiskA2' + path, size=len(self.content), sha256=digest, hits=hits))
        del self.content

    def write(self, data):
        self.content.extend(data)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('common', type=Path)
    parser.add_argument('private', type=Path)
    args = parser.parse_args()
    args.private.mkdir(parents=True, exist_ok=True)
    scan = Scan(args.private)
    print(map_files(args.common, scan), sum(row['size'] for row in scan.rows))
    (args.private / 'map.json').write_text(json.dumps(scan.rows), encoding='utf8')
    print([r['path'] for r in scan.rows if r['hits']])
