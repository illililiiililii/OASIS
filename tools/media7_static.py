"""Read-only .061 static H.264 and late binding probes. No original bytes exported."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import contextmanager
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import pack, unpack_from

from accel_inventory import Stock, file_pe, tables, calls
from build_gd13my_diska import app_files, map_files
from extract_spd import read_members

DOC = Path(__file__).resolve().parents[1] / 'docs/research/gd13my-hardware-acceleration'
# Nonzero tails of the H.264 alpha/beta threshold tables. Independent of leading padding.
# Compare h264bsd_deblocking.c alphas[16:] and betas[16:] in the local source tree.
TABLES = dict(
    alpha=[4,4,5,6,7,8,9,10,12,13,15,17,20,22,25,28,32,36,40,45,50,56,63,71,80,90,101,113,127,144,162,182,203,226,255,255],
    beta=[2,2,2,3,3,3,3,4,4,4,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13,14,14,15,15,16,16,17,17,18,18],
    qpc=[29,30,31,32,32,33,34,34,35,35,36,36,37,37,37,38,38,38,39,39,39,39],
    zigzag4=[0,1,4,8,5,2,3,6,9,12,13,10,7,11,14,15],
)
PATTERNS = {name+'-'+typ: pack('<'+typ*len(nums), *nums)
            for name, nums in TABLES.items() for typ in 'BHI'}
TARGETS = {'LoadLibraryW': 0, 'GetProcAddressW': 1, 'CreateFileW': 0}
PICKS = re.compile(r'vid1:|dsp1:|cam1:|libvideo|codec|h\.?264|mpeg|avcdec|omx|ddraw|directdraw|gles|egl|dshow|quartz', re.I)


def dynamic(parts, base, imports, exports, report):
    edges, indirect = calls(parts, base, imports)
    labels = {}
    for key, (lib, name) in imports.items():
        if isinstance(name, int):
            name = exports.get((lib.lower(), name))
        if name in TARGETS:
            labels[key] = name
    if not labels:
        return
    def read(offset, n=4):
        for va, data, _, _ in parts:
            if va <= offset < va+len(data):
                return data[offset-va:offset-va+n]
        return b''
    def word(at):
        return int.from_bytes(read(at), 'little')

    for thunk, key in indirect.items():
        if key not in labels:
            continue
        api = labels[key]
        reg = TARGETS[api]
        # Simple direct call to a veneer, or a call through a local import.
        if word(thunk+8) == 0xe12fff1c:
            sites = [ins for ins, dest in edges if dest == thunk]
        else:
            reg_iat = word(thunk) >> 12 & 15
            sites = [x for x in range(thunk+4, thunk+28, 4)
                     if word(x) == (0xe590f000 | reg_iat << 16) and word(x-4) == 0xe1a0e00f][:1]
        for site in sites:
            report.counts[api+'.sites'] += 1
            # Only simple straight-line AL instructions after a PC-relative load.
            for pc in range(site-4, site-52, -4):
                op = word(pc)
                if op >> 28 != 14 or op & 0x0e000000 == 0x0a000000:
                    break
                rd = op >> 12 & 15
                if rd != reg:
                    # Reject multiply/writeback/multi-register operations and indirect control flow.
                    if (op & 0x0c000000 == 0x08000000 or op & 0x0ffffff0 == 0x012fff10 or
                            op & 0x0ffffff0 == 0x012fff30 or rd == 15):
                        break
                    continue
                if op & 0x0f7f0000 == 0x051f0000:
                    literal = pc + 8 + (op & 4095) * (1 if op & 0x800000 else -1)
                    offset = word(literal) - base
                    raw = read(offset, 260)
                    match = re.match(rb'(?:[\x20-\x7e]\0){4,}\0\0', raw)
                    if match:
                        text = match[0][:-2].decode('utf-16le')
                        report.counts[api+'.literal'] += 1
                        if PICKS.search(text):
                            report.links.append((report.current, hex(site), api, hex(pc), hex(offset), text))
                break


class Survey(Stock):
    def __init__(self):
        with (DOC/'inventory.tsv').open(encoding='utf-8-sig') as fh:
            self.expected = {r['path']: r['sha256'] for r in csv.DictReader(fh, delimiter='\t')}
        self.counts = Counter()
        self.links, self.matches, self.modules = [], [], []

    def scan(self, path, data, image=None, position=''):
        if self.expected.pop(path) != sha256(data).hexdigest():
            raise ValueError(path)
        self.counts['rows'] += 1
        base, parts, dirs = image or file_pe(data)
        for name, pattern in PATTERNS.items():
            pos = data.find(pattern)
            if pos >= 0:
                self.matches.append((path, name, hex(pos)))
        if base:
            ex, im = tables(parts, dirs)
            self.modules.append((path, base, parts, ex, im))

    def makedirs(self, *args, **kwargs):
        pass

    @contextmanager
    def openbin(self, path, mode):
        self.path = 'DiskA2' + path
        self.hasher, self.tail, self.size = sha256(), b'', 0
        yield self
        if self.expected.pop(self.path) != self.hasher.hexdigest():
            raise ValueError(path)
        self.counts['rows'] += 1

    def write(self, data):
        self.hasher.update(data)
        for name, pattern in PATTERNS.items():
            pos = data.find(pattern)
            if pos >= 0:
                self.matches.append((self.path, name, hex(self.size + pos)))
            boundary = self.tail + data[:len(pattern)-1]
            pos = boundary.find(pattern, max(0, len(self.tail)-len(pattern)+1))
            if 0 <= pos < len(self.tail):
                self.matches.append((self.path, name, hex(self.size - len(self.tail) + pos)))
        self.size += len(data)
        self.tail = (self.tail + data[-144:])[-144:]

    def measure(self, source):
        root = source/'GD13MY'
        for f in sorted([*source.glob('*.*'), *root.glob('*.*')]):
            if f.is_file() and '.spd.' not in f.name:
                self.scan(f.relative_to(source).as_posix(), f.read_bytes())
        for path, block in app_files((root/'APP.hdr').read_bytes(), (root/'APP.spd.000').read_bytes()):
            self.scan('DiskA'+path, block)
        for kind in ['BSP','MICOM']:
            for _, _, data, entry, _ in read_members((root/f'{kind}.hdr').read_bytes(),
                                                      (root/f'{kind}.spd.000').read_bytes()):
                self.scan(kind+'/'+entry['name'], data)
                if data.startswith(b'B000FF\n'):
                    self.kernel(data)
        exports = {}
        for path, _, _, ex, _ in self.modules:
            for ord_, (_, name) in ex.items():
                key = (Path(path).name.lower(), ord_)
                exports[key] = name if exports.get(key, name) == name else None
        for path, base, parts, _, im in self.modules:
            self.current = path
            dynamic(parts, base, im, exports, self)
        self.counts['modules'] = len(self.modules)
        map_files(source/'COMMON', self)
        if self.expected:
            raise ValueError(len(self.expected))
        return dict(counts=self.counts, tables=self.matches, literal_candidates=self.links)


if __name__ == '__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('--control', type=Path, required=True, help='Known h264bsd-enabled ARM DLL')
    a = p.parse_args()
    control = a.control.read_bytes()
    hits = [k for k,v in PATTERNS.items() if v in control]
    if not {'alpha-B','beta-B'} <= set(hits):
        raise ValueError('Missing positive control')
    result = Survey().measure(a.source)
    result['control'] = [sha256(control).hexdigest(), hits]
    print(json.dumps(result, indent=2))
