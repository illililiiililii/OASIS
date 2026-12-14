"""Read-only GD13MY acceleration survey. Raw symbol and string indexes stay private."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

from accel_inventory_map import containers
from build_gd13my_diska import app_files
from extract_spd import read_members
from inspect_ce import inspect_rom, module_headers
from inspect_firmware import pe
from phase1_rom import expand

TERMS = re.compile(
    r'h\.?264|avcdec|mpeg[ -]?[124]|divx|xvid|wmv|wma|mp3|aacdec|AC3DEC|vorbis|'
    r'DSP1:|VID1:|DSP_Bridge|videodev|libvideo|DSP/BIOS|DSPLINK|codec.engine|VIDDEC|XDAIS|XDM_|'
    r'directshow|quartz\.dll|filtergraph|openmax|omx_|ddraw|directdraw|DDGPE|'
    r'OpenGL|GLES|EGL[A-Z]|PowerVR|SGX5|IVA2|DISPC|OMAP_DSS|VRFB|'
    r'dma[a-z]*channel|AllocPhysMem|VirtualCopy|CacheRangeFlush|'
    r'UYVY|YUY2|NV12|I420|YV12|YUV|overlay|ExtEscape|'
    r'CAM1:|CAMERA|rearview|OMAP35|OMAP37|DM37|C64X|NEON|VFP|WaveOut|WaveIn|A2DP|'
    r'mciSend|mediaplayer|wmplayer|aviplay|dvdplay|dshow', re.I)
SELECT = re.compile(r'CreateFileW|DeviceIoControl|CreateProcessW|LoadLibraryW|GetProcAddressW|'
                    r'StretchDIBits|BitBlt|StretchBlt|MmMapIoSpace|InterruptInitialize|CeOpenCallerBuffer', re.I)


def xip(row, read):
    hdr, _, sections = module_headers(row, read)
    base, = struct.unpack_from('<I', hdr, 8)
    parts = []
    for size, rva, packed, va, runtime, flags, _ in sections:
        if not packed:
            continue
        data = read(va, packed if flags & 0x2000 else min(size, packed))[0]
        if flags & 0x2000:
            data = expand(data, int.from_bytes(data[:3], 'little'))
            if len(data) > size:
                raise ValueError(row['name'])
        parts.append((rva, data, flags, runtime))
    return base, parts, struct.unpack_from('<4I', hdr, 36)


def file_pe(data):
    info = pe(data)
    if not info or info['optional_magic'] != '0x10b':
        return 0, [(0, data, 0, 0)], (0,)*4
    base = int(info['image_base'], 16)
    start = info['pe_offset'] + 24
    sec = start + struct.unpack_from('<H', data, start-4)[0]
    parts = []
    for i, section in enumerate(info['sections']):
        pos = section['raw_pointer']
        flags, = struct.unpack_from('<I', data, sec + i*40 + 36)
        parts.append((section['rva'], data[pos:pos+section['raw_size']], flags, base+section['rva']))
    return base, parts, struct.unpack_from('<4I', data, start + 96)


def tables(parts, directories):
    def raw(at, size):
        for rva, data, _, _ in parts:
            if 0 <= at-rva < len(data):
                return data[at-rva:at-rva+size]
        raise ValueError(hex(at))

    def nums(at, fmt):
        return struct.unpack(fmt, raw(at, struct.calcsize(fmt)))

    def name(at):
        return raw(at, 512).split(b'\0', 1)[0].decode('ascii', 'replace')

    exports, imports = {}, {}
    ex, length, desc, _ = directories
    if ex and length >= 40:
        base, count, named, funcs, names, ids = nums(ex+16, '<6I')
        if not named <= count <= 30000:
            raise ValueError('export table')
        for i in range(count):
            target, = nums(funcs+4*i, '<I')
            if target:
                exports[base+i] = [target, '']
        for i in range(named):
            index, = nums(ids+2*i, '<H')
            ptr, = nums(names+4*i, '<I')
            exports.setdefault(base+index, [0, ''])[1] = name(ptr)
    if desc:
        for i in range(1024):
            lookup, _, _, addr, thunk = nums(desc+i*20, '<5I')
            if not addr:
                break
            lib = name(addr)
            for n in range(16000):
                value, = nums((lookup or thunk)+4*n, '<I')
                if not value:
                    break
                imports[thunk+4*n] = [lib, value & 65535 if value >> 31 else name(value+2)]
    return exports, imports


def calls(parts, base, imports):
    # Conservative A32 syntactic direct branches and local IAT literal thunks.
    edges, indirect = [], {}
    for rva, data, flags, runtime in parts:
        if not flags & 0x20000000:
            continue
        words = memoryview(data)[:len(data)//4*4].cast('I')
        for i, ins in enumerate(words):
            at = rva + i*4
            if ins & 0xf000000 == 0xb000000 and ins >> 28 != 15:
                dest = at + 8 + (((ins & 0xffffff) ^ 0x800000) - 0x800000)*4
                if rva <= dest < rva+len(data):
                    edges.append([at, dest])
            if ins & 0x0f7f0000 != 0x051f0000:
                continue
            offset = 4*i+8+(1 if ins & 0x800000 else -1)*(ins & 4095)
            if not 0 <= offset <= len(data)-4:
                continue
            reg = ins >> 12 & 15
            loc = struct.unpack_from('<I', data, offset)[0] - base
            if loc not in imports:
                continue
            if (reg == 12 and i+2 < len(words) and
                    words[i+1] == 0xe59cc000 and words[i+2] == 0xe12fff1c):
                indirect[at] = loc
            for step in range(1, 7):
                if i+step < len(words) and words[i+step] & 0x0fffffff == (0x0590f000 | reg << 16):
                    indirect[at] = loc
    return edges, indirect


def shuttle(block, base, parts):
    """Look for at least 3 adjacent stock-style external-memory DSP records."""
    for marker in re.finditer(rb'[\xc0-\xff]\x83', block):
        start = marker.start()-2
        if start < 0 or start % 4 or start+36 > len(block):
            continue
        for dst, size, ptr in struct.iter_unpack('<3I', block[start:start+36]):
            if not (0x83c00000 <= dst and 0 < size <= 0x84000000-dst):
                break
            if not any(0 <= ptr-base-rva <= len(data)-size for rva, data, _, _ in parts):
                break
        else:
            yield start


def strings(data):
    for m in re.finditer(rb'[\x20-\x7e]{4,}', data):
        yield m.start(), 'a', m[0].decode('ascii')
    for m in re.finditer(rb'(?:[\x20-\x7e]\x00){4,}', data):
        yield m.start(), 'w', m[0].decode('utf-16le')


class Stock:
    def __init__(self, output):
        self.output = output
        self.index = {}

    def scan(self, path, data, image=None, position=''):
        base, parts, dirs = image or file_pe(data)
        row = {'sha256': sha256(data).hexdigest(), 'size': len(data), 'toc': position,
               'base': base, 'hits': {}, 'embedded': [], 'strings': 0}
        self.index[path] = row
        try:
            ex, im = tables(parts, dirs)
        except (ValueError, struct.error) as exc:
            row['error'] = str(exc)
            ex, im = {}, {}
        row['exports'], row['imports'] = ex, im
        edges, indirect = calls(parts, base, im)
        row['thunks'] = indirect
        row['bl'] = edges
        with self.output.open('a', encoding='utf8') as stream:
            for start, block, _, _ in parts:
                for pos, encoding, text in strings(block):
                    stream.write(json.dumps((path, start+pos, encoding, text)) + '\n')
                    row['strings'] += 1
                    for m in TERMS.finditer(text):
                        row['hits'].setdefault(m[0].lower(), start+pos+m.start()*(2 if encoding == 'w' else 1))
                row['embedded'].extend((start+p, 'shuttle') for p in shuttle(block, base, parts))
                row['embedded'].extend((start+p, name) for p, name in containers(block))
        if not image and base:
            row['embedded'].extend((p, 'raw-'+name) for p, name in containers(data) if p)
        if path == 'NK/file/dsp_bridge.dll':
            from inspect_gd13my_dsp import inventory
            row['shuttle'] = inventory(data)
        row['embedded'] = sorted(set(row['embedded']))

    def kernel(self, data):
        rom, read = inspect_rom(data, include_reader=True)
        self.layout = {k: v for k, v in rom.items() if k != 'contents'}
        for row in rom['contents']:
            path = 'NK/' + row['kind'] + '/' + row['name']
            if row['kind'] == 'module':
                image = xip(row, read)
                block = b''.join(part[1] for part in image[1])
                self.scan(path, block, image, row['record_offset'])
            else:
                block = read(row['stored_va'], row['packed'])[0]
                if row['packed'] != row['unpacked']:
                    block = expand(block, row['unpacked'])
                self.scan(path, block, position=row['record_offset'])

    def run(self, source):
        self.output.write_text('', encoding='utf8')
        root = source / 'GD13MY'
        for file in sorted([*source.glob('*.*'), *root.glob('*.*')]):
            if file.is_file() and '.spd.' not in file.name:
                self.scan(str(file.relative_to(source).as_posix()), file.read_bytes())
        for name, data in app_files((root/'APP.hdr').read_bytes(), (root/'APP.spd.000').read_bytes()):
            self.scan('DiskA' + name, data)
        for kind in ('BSP', 'MICOM'):
            for _, _, data, entry, _ in read_members((root/f'{kind}.hdr').read_bytes(),
                                                     (root/f'{kind}.spd.000').read_bytes()):
                self.scan(kind + '/' + entry['name'], data)
                if data.startswith(b'B000FF\n'):
                    self.kernel(data)
        for row in json.loads(self.output.with_name('map.json').read_bytes()):
            if row['hits']:
                data = self.output.with_name(row['sha256']).read_bytes()
                if sha256(data).hexdigest() != row['sha256']:
                    raise ValueError(row['path'])
                self.scan(row['path'], data)
        return dict(layout=self.layout, modules=self.index)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('private', type=Path)
    args = parser.parse_args()
    stock = Stock(args.private/'strings.jsonl')
    report = stock.run(args.source)
    (args.private/'symbols.json').write_text(json.dumps(report), encoding='utf8')
    print(len(stock.index), [(k,v['error']) for k,v in stock.index.items() if 'error' in v])
