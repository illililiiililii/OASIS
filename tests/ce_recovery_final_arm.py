"""ARM unit test for the reader's final inventory, size and critical-content checks.

Extract the actual final block into a non-deployable ARM ELF. Precondition: all
57 source files already verified against the pinned manifest on the host. This
is not a full ARM boot, full ARM preflight, model approval or installation.
"""
import argparse
from collections import Counter
from hashlib import file_digest, sha256
import json
from pathlib import Path, PureWindowsPath
import re
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP, UC_CPU_ARM_CORTEX_A8

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from build_ce_recovery_reader import array, constants, PIN

API = ('GetFileSize', 'SetFilePointer', 'ReadFile', 'FindFirstFileW', 'FindNextFileW', 'FindClose', 'GetLastError')
STACK, SCAN, RETURN = 0x10000000, 0x20000000, 0x30000000


def fixture(manifest, tree):
    data = manifest.read_bytes()
    if sha256(data).hexdigest() != PIN:
        raise ValueError('Unknown manifest')
    files = json.loads(data)['files']
    tree = tree.resolve(strict=True)
    expected = {tree / f for f in files}
    assert {p for p in tree.rglob('*') if p.is_file()} == expected
    for name, spec in files.items():
        p = tree / name
        assert p.resolve(strict=True).is_relative_to(tree) and p.stat().st_size == spec['bytes']
        with p.open('rb') as stream:
            assert file_digest(stream, 'sha256').hexdigest() == spec['sha256']
    trusted = constants(manifest, tree)
    order = [json.loads(s).replace('\\', '/') for s in re.findall(r'^\{L("[^"]+")', trusted, re.M)]
    assert len(order) == len(files) == 57 and set(order) == set(files)
    assert order[:4] == ['model.bin', 'app.hdr', 'app.spd.000', 'install.exe']
    return trusted, order, files


def compact(trusted, order, tree):
    """ARM-only reduced data. Keep real paths, header and installer. Never a PE."""
    from zlib import crc32
    specs = {}
    prefix = trusted.split('static const File files[] = {')[0]
    lines = [prefix, 'static const File files[] = {']
    for i, key in enumerate(order):
        limit = 65537 if i == 2 else (346112 if i in (1, 3) else 64)
        with (tree / key).open('rb') as src:
            data = src.read(limit)

        specs[key] = {'bytes': len(data)}
        path = json.dumps(str(PureWindowsPath(key)))
        check = crc32(data)
        lines.append(f'{{L{path},{len(data)},{array(sha256(data).digest())},'
                     f'1,{check}U,1,{{{check}U}}}},')
    return chr(10).join(lines + ['};']), specs


def compile_test(tmp, args, trusted, manual):
    ce = ROOT / 'src/ce'
    src = (ce / 'experiments/ce_recovery_reader.c').read_text(encoding='utf8')
    init = src[src.index('    for (i = 0; i < 256; ++i)'):src.index('    if (!inventory(s, root, L"")) return 2;')]
    final = src[src.index('    memset(s->seen, 0, sizeof(s->seen));'):src.index('static int run(')]
    assert final.count('return 6;') >= 4 and final.endswith('}\n\n')
    (tmp / 'trusted.h').write_text(trusted, encoding='ascii')
    unit = tmp / 'test.c'
    unit.write_text('#include "experiments/ce_recovery_reader.c"\n'
                    'int exercise(Scan *s) {\n'
                    '    const WCHAR *root = L"fixture";\n'
                    '    unsigned i, j;\n'
                    '    for (i = 0; i < COUNT(files); ++i) s->handles[i] = (HANDLE)(100 + i);\n'
                    + init + final, encoding='ascii')
    stubs = tmp / 'stubs.S'
    stubs.write_text('.text\n.arm\n' + ''.join(
        f'.global {symbol}\n{symbol}:\n  bx lr\n' for symbol in API), encoding='ascii')
    b = args.bearssl.resolve()
    sources = [unit, stubs, b / 'src/hash/md5.c', b / 'src/hash/sha2small.c']
    sources += [b / f'src/codec/{op}32{order}.c' for op in ('enc', 'dec') for order in ('le', 'be')]
    exe = tmp / 'unit.elf'
    subprocess.run([args.gcc.resolve(), '-march=armv4t', '-marm', '-O2', '-ffreestanding',
                    '-fshort-wchar', '-ffunction-sections', '-fdata-sections', '-nostdlib',
                    '-static', '-Wl,--gc-sections,-e,exercise,-Ttext=0x10000', '-DZ_SOLO', '-DNO_GZIP',
                    *(['-DOASIS_REHASH_ALL'] if args.rehash_all else []),
                    *(['-DGD13MY_MANUAL_INVENTORY'] if manual else []),
                    *['-I' + str(p) for p in (tmp, ce, args.zlib.resolve(), b / 'inc', b / 'src')],
                    *sources, '-lc', '-lgcc', '-o', exe], check=True, cwd=tmp)
    with exe.open('rb') as stream:
        elf = ELFFile(stream)
        code = [(s['sh_addr'], s.data()) for s in elf.iter_sections() if s['sh_flags'] & 2]
        api = {s['st_value']: s.name for s in elf.get_section_by_name('.symtab').iter_symbols() if s.name in API}
        assert set(api.values()) == set(API)
        return elf.header['e_entry'], code, api, sha256(final.encode()).hexdigest()


def run(image, order, specs, tree, fault, manual, strict=False):
    entry, sections, api, _ = image
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
    cpu.mem_map(0x10000, 0x100000)
    for start, data in sections:
        cpu.mem_write(start, data)
    cpu.mem_map(STACK, 65536)
    cpu.mem_map(SCAN, 128 * 1024)
    cpu.mem_map(RETURN, 4096)
    cpu.reg_write(UC_ARM_REG_R0, SCAN)
    cpu.reg_write(UC_ARM_REG_SP, STACK + 65536)
    cpu.reg_write(UC_ARM_REG_LR, RETURN)
    positions, searches = {}, {}
    sizes, rewinds = [], []
    calls = Counter()
    injected = False

    def put(address, word):
        cpu.mem_write(address, struct.pack('<I', word))

    def dispatch(name, a, b, c, d):
        nonlocal injected
        calls[name] += 1
        if name == 'GetLastError':
            return 18
        if name == 'FindClose':
            del searches[a]
            return 1
        if name in ('FindFirstFileW', 'FindNextFileW'):
            first = name == 'FindFirstFileW'
            if first:
                pattern = bytes(cpu.mem_read(a, 520)).decode('utf-16-le', 'replace').split('\0')[0]
                path = PureWindowsPath(pattern.lower())
                assert path.parts[0] == 'fixture' and path.name == '*' and '..' not in path.parts
                folder = tree.joinpath(*path.parts[1:-1])
                items = list(folder.iterdir())
                if folder == tree and fault == 'missing':
                    items = [p for p in items if p.name.lower() != 'app.hdr']
                    injected = True
                if folder == tree and fault == 'duplicate':
                    items.append(tree / 'model.bin')
                    injected = True
                a = 500 + calls[name]
                searches[a] = iter(items)
            item = next(searches[a], None)
            if item is None:
                return 0xffffffff if first else 0
            put(b, 16 if item.is_dir() else 0)
            cpu.mem_write(b + 40, (item.name + '\0').encode('utf-16-le'))
            return a if first else 1
        assert 100 <= a < 157
        key = order[a - 100]
        if name == 'GetFileSize':
            sizes.append(key)
            high = fault == 'high-last' and key == order[-1]
            low = fault == 'size-payload' and key == order[2]
            low |= fault == 'late-size' and len(sizes) == 58
            injected |= high or low
            put(b, int(high))
            return specs[key]['bytes'] + int(low)
        if name == 'SetFilePointer':
            assert (b, c, d) == (0, 0, 0) and (strict or key in (order[0], order[1], order[3]))
            rewinds.append(key)
            if fault == 'seek' and key == order[1]:
                injected = True
                return 0xffffffff
            positions[key] = 0
            return 0
        assert name == 'ReadFile' and key in positions
        with (tree / key).open('rb') as stream:
            stream.seek(positions[key])
            assert positions[key] + c <= specs[key]['bytes']
            data = stream.read(c)
        assert len(data) == c
        positions[key] += c
        if fault == key and positions[key] == specs[key]['bytes']:
            data = data[:-1] + bytes([data[-1] ^ 1])
            injected = True
        if fault == 'short' and key == order[1]:
            data = data[:-1]
            injected = True
        cpu.mem_write(b, data)
        put(d, len(data))
        return 1

    def hook(uc, pc, size, unused):
        args = [uc.reg_read(UC_ARM_REG_R0 + i) for i in range(4)]
        uc.reg_write(UC_ARM_REG_R0, dispatch(api[pc], *args))

    for pc in api:
        cpu.hook_add(UC_HOOK_CODE, hook, begin=pc, end=pc)
    cpu.emu_start(entry, RETURN, timeout=60_000_000)
    status = cpu.reg_read(UC_ARM_REG_R0)
    assert cpu.reg_read(UC_ARM_REG_PC) == RETURN and not searches
    assert injected == bool(fault) and status == (6 if fault else (10 if manual else 0)), (fault, status)
    if not fault:
        assert sizes == (order * 2 if strict else order)
        assert rewinds == (order if strict else [order[0], order[1], order[3]])
        assert positions == {k: specs[k]['bytes'] for k in rewinds}
    return dict(fault=fault or 'clean', status=status, sizes=len(sizes), rewind=rewinds, bytes=sum(positions.values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('manifest', 'tree', 'gcc', 'bearssl', 'zlib'):
        parser.add_argument('--' + arg, required=True, type=Path)
    parser.add_argument('--rehash-all', action='store_true', help='Reduced ARM fixture only')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Assertions required')
    trusted, order, files = fixture(args.manifest, args.tree)
    print(json.dumps(dict(host_verified_files=len(files), bytes=sum(row['bytes'] for row in files.values()))), flush=True)
    if args.rehash_all:
        trusted, files = compact(trusted, order, args.tree)
        print(json.dumps(dict(reduced_arm_bytes=sum(row['bytes'] for row in files.values()))))
    with TemporaryDirectory() as directory:
        for manual in (False, True):
            image = compile_test(Path(directory), args, trusted, manual)
            faults = ('', 'missing', 'duplicate', 'high-last', 'size-payload', 'seek', 'short',
                      'model.bin', 'app.hdr', 'install.exe')
            if args.rehash_all:
                faults = ('', order[2], order[9], order[-1], 'late-size', 'seek', 'short')
            for fault in faults:
                result = run(image, order, files, args.tree, fault, manual, args.rehash_all)
                if args.rehash_all:
                    result['rewind_count'] = len(result.pop('rewind'))
                print(json.dumps(dict(strict=args.rehash_all, block=image[-1], manual=manual, **result)), flush=True)
