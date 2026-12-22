"""Read-only GD product comparison. Emit selected identifiers, not binaries or user data."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess

from inspect_standard_gen4_components import SYSTEM
from inspect_standard_gen4_odex import Index, u32

# DEX code_item -> offsets in bytes from insns. Dynamic dispatch stays opaque.
POINTS = {
    'app/HKMC_GalReceiver': {
        0xb46d0: 'c d8 da f8', 0xbf57c: '2 3e', 0xbb7bc: '2e 32', 0xbd720: '7e 82',
        0xb45b4: '14 1e 26 2e', 0xb9ddc: '0', 0xb9fc0: '0',
    },
    'framework/framework': {
        0x4c6568: '4 a 38', 0x4c6d60: '12',
        0x4c72b4: '0 a e 16 18 1c', 0x4c7070: '0 a e 16 18 1c',
    },
    'app/Launcher2': {
        0x3c6d4: 'c', 0x3c710: 'a', 0x3c74c: '18', 0x3c978: 'a',
        0x3c78c: '12 22 3a', 0x5e3bc: '0 8 10 18 20 28 38 40',
        0x5cacc: '16c', 0x5c0a8: 'ac f2 13c', 0x5d9fc: '58',
        0x5c6fc: '2c 2e 36 38 44 46', 0x5d524: '0',
        0x5d6e8: 'e 12 2a 3c f0 f6 108 10e 122 126 12a 12e 134 138 13c 140 156 174 188 18c',
        0x59770: '28 3e 94 aa c0', 0x5a074: '8 20 3a 52 b2 ca 10c 124 178 190 1a2 1ba 1f6',
        0x5b804: '6e a0 ac bc c4', 0x51e3c: '0 4 12 16 2c', 0x47af4: '2c', 0x4d734: 'c6 25c 3f2', 0x5f480: '1c 3c',
    },
    'app/HKMC_AllMenu': {
        0x10cc4: '92', 0x10e6c: '6a', 0x5d64: '0 32 34 3c c4 c6 cc',
        0xc808: '0', 0xa6d0: '10ca 10fe', 0x5fcc: '19c6 4092',
    },
    'app/HKMC_MyMenu': {0xf7d8: '0 32 34 3c 80 82 88', 0x174b0: '0', 0x19464: '134 138'},
    'app/HKMC_MediaGate': {0x772c: '14', 0x8bd0: '44 e2 e8 ee'},
    'app/HKMC_IBoxSystemUI': {
        0x13d28: '2e 52 96', 0xea88: '0 1c', 0x1b5f8: '48 74 ca',
    },
    'framework/com.windriver': {
        0x1a8d3c: '816', 0x1ad4d8: '30e', 0x1c78dc: '7c 88',
        0x1d8b54: '1c 2e f6 11e 1fc 200 208 210',
        0x1b8494: '12 11a 130 148 15c 174', 0x1b8b04: '4 3a 48 5e 74 92 98 ac',
        0x1b75c8: '1a 15e 246 358 4f8 9b4 9be',
        0x1b5a24: '80 a8 27c 3c6 3ca 3d2 3da 3ea 3fe 58e 69a',
    },
}


class Member:
    def __init__(self, image, name):
        self.image = image
        self.name = name

    def read_bytes(self):
        return subprocess.check_output(['7z', 'x', '-so', self.image, self.name + '.odex'])


def predicate(rows, offset, test_register, limit_register, target, op):
    # Validate the actual register pair, literal, comparison and target, incl. byte units.
    _, lit, _ = rows[offset - 2]
    code, branch, info = rows[offset]
    if (len(lit) != 2 or lit[0] != 0x12 or lit[1] & 15 != limit_register
            or code != op or branch[1] != test_register + 16 * limit_register
            or info != f'branch {target:x}'):
        raise ValueError(f'unexpected comparison at {offset:x}')
    return int.from_bytes(lit[1:], 'little', signed=True) >> 4


def generation4(image):
    with image.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != SYSTEM:
            raise ValueError('different system image')
    yield 'system.img ' + SYSTEM
    limits = []
    for member, offsets in POINTS.items():
        d = Index(Member(image, member))
        by_address = {addr: idx for idx, addr in d.defined.items() if addr}
        yield '\n' + member
        for address, points in offsets.items():
            idx = by_address[address]
            c, n = d.methods[idx]
            end = address + 16 + 2 * u32(d.b, address + 12)
            digest = hashlib.sha256(d.b[address:end]).hexdigest()
            yield f'{address:x} {c.split("/")[-1][:-1]}.{n} header+insns {digest}'
            rows = {o: (op, bytes.fromhex(b), s) for o, op, b, s in d.trace(idx)}
            if address in (0x4c72b4, 0x4c7070):
                limits.append(predicate(rows, 0x18, 3, 4, 0x1e, 0x34))  # if-lt
            elif address == 0x5c6fc:
                limits.append(predicate(rows, 0x2e, 3, 0, 0x40, 0x33))  # if-ne
            elif address in (0x5d64, 0xf7d8):
                limits.append(predicate(rows, 0x34, 6, 1, 0xc0 if address == 0x5d64 else 0x7c, 0x33))
            for point in points.split():
                op, _, label = rows[int(point, 16)]
                if not label:
                    raise ValueError((member, address, point))
                yield f'  +{point} op={op:02x} {label}'
    if limits != [4, 6, 6, 6, 6]:
        raise ValueError(limits)
    yield '\nPredicate examples only (not observed transitions).'
    yield 'input connected activated home all my'
    for s in [1, 2, 3, 4, 5, 6, 7]:
        flags = [s >= limits[0], s >= limits[1]] + [s == n for n in limits[2:]]
        yield str(s) + ' ' + ' '.join(str(int(v)) for v in flags)


def stock_checks(leaf, pe):
    # Resolve only references at known .061 VAs. Do not invoke any target API.
    from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
    from struct import unpack

    def word(va):
        return unpack('<I', pe.get_data(va - pe.OPTIONAL_HEADER.ImageBase, 4))[0]

    if leaf == 'LibSound.dll':
        arm = Cs(CS_ARCH_ARM, CS_MODE_ARM)
        for va, offset in [(0x1011e0, 0x44), (0x10122c, 0x48), (0x10123c, 0x4c)]:
            ops = [(m.mnemonic, m.op_str) for m in arm.disasm(
                pe.get_data(va - pe.OPTIONAL_HEADER.ImageBase, 12), va)]
            if (word(va + 12) != 0x104060 or ops != [
                    ('ldr', 'r3, [pc, #4]'), ('ldr', f'r0, [r3, #{offset:#x}]'), ('mov', 'pc, lr')]):
                raise ValueError('unexpected volume getter')
            yield f'  ARM {va:x} read 104060+{offset:x}'
    if leaf == 'LibUSB.dll':
        for load, slot, via, target in [(0x112598, 0x112744, 0x1125bc, 0x120170),
                                        (0x113c28, 0x113fb0, 0x113c30, 0x120178),
                                        (0x1148b0, 0x114a90, 0x1148b8, 0x120178)]:
            reg = 1 if target == 0x120170 else 3
            if (word(load) != 0xe59f0000 + (reg << 12) + slot - load - 8 or word(slot) != target
                    or word(via - 4) != 0xe1a0e00f or word(via) != 0xe590f000 + (reg << 16)):
                raise ValueError('unexpected USB import reference')
            yield f'  ARM {load:x} literal {slot:x} indirect call {via:x} IAT {target:x}'
    if leaf == 'GDdNavi.exe':
        for ref, expected in [(0x25414, '등록지점편집'), (0x25428, '안내중지/재개'),
                              (0x25444, '최근검색지'), (0x25448, '최근목적지'), (0x25ea0, '안내중지/재개')]:
            addr = word(ref)
            raw = pe.get_data(addr - pe.OPTIONAL_HEADER.ImageBase, 2 * (1 + len(expected)))
            if raw != (expected + chr(0)).encode('utf-16le'):
                raise ValueError('unexpected NAVI text')
            yield f'  VA {ref:x} -> {addr:x} {expected}'


def generation2():
    import pefile
    from av10_keep import OEM, OFFICIAL, app_files, load

    pair = load(OEM / 'GD13MY')
    if tuple(hashlib.sha256(data).hexdigest() for data in pair) != OFFICIAL:
        raise ValueError('different APP')
    files = dict(app_files(*pair))
    if len(files) != 119:
        raise ValueError('different member count')
    yield '\nGD13MY .061 APP 119'
    api = re.compile(r'^(lBackup.*(Last|Read|Save)|lSound.*(Vol|Mute|Authority|Before|Fad)|'
                     r'lUSB.*(Folder|CurFile|Resume|List)|lSystem.*(Mode|Dev|Call|Rear|Speed|Navi)|'
                     r'lDATC.*(Temp|Status)|[?](Delete|Remove)(RecentPhone|PhoneBook))', re.I)
    for path, data in sorted(files.items()):
        leaf = path.rsplit('/', 1)[-1]
        if leaf not in ('GDdmedia.exe', 'GDdNavi.exe', 'GDDVoiceHandler.exe', 'btHAbigP.exe',
                        'LibUSB.dll', 'LibSound.dll', 'LibBackup.dll', 'LibSystem.dll',
                        'LibDATC.dll', 'BTDB.dll', 'LibRadio.dll', 'LibDMB.dll'):
            continue
        yield f'{leaf} {hashlib.sha256(data).hexdigest()}'
        with pefile.PE(data=data, fast_load=True) as pe:
            pe.parse_data_directories([0, 1])
            yield from stock_checks(leaf, pe)
            for lib in getattr(pe, 'DIRECTORY_ENTRY_IMPORT', []):
                for item in lib.imports:
                    name = (item.name or b'').decode('ascii')
                    if api.search(name):
                        yield f'  IAT {item.address:x} {lib.dll.decode("ascii")} {name}'
            if hasattr(pe, 'DIRECTORY_ENTRY_EXPORT'):
                for item in pe.DIRECTORY_ENTRY_EXPORT.symbols:
                    name = (item.name or b'').decode('ascii')
                    if api.search(name):
                        yield f'  export RVA {item.address:x} {name}'
        for text in '등록지점편집 자택 특별등록지점 최근목적지 최근검색지 안내중지 자동연결설정 최근통화목록_삭제 전화번호부_삭제 벨소리음량과_통화음량을_설정합니다'.split():
            text = text.replace('_', ' ')
            pos = data.find(text.encode('utf-16le'))
            if pos >= 0:
                yield f'  UTF16 file+{pos:x} {text}'


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('image', type=Path)
    cli.add_argument('--check', type=Path, help='compare with the saved UTF-8 listing')
    args = cli.parse_args()
    report = '\n'.join([*generation4(args.image), *generation2()]) + '\n'
    if args.check:
        if report != args.check.read_text(encoding='utf-8'):
            raise SystemExit('evidence mismatch')
        print('Matched', len(report.splitlines()), 'lines')
    else:
        print(report, end='')
