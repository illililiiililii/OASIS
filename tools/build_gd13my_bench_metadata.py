"""Derive .061 APP-only bench metadata against the full official media inventory."""

import argparse
import hashlib
from pathlib import Path
from zlib import crc32

from build_gd13my_app_archive import ARCHIVE_NAMES, validate_output_scope
from verify_gd13my_app import read_archive


def reference(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f'Unexpected .061 reference: {path}')
    return data


def derive(source, archive, *, retained_return=False, side_return=False, a009_stock_return=False, a010_return=None):
    model = source / 'GD13MY'
    ini = reference(model / 'install.ini', '6d1e4a7ab827b00d9ddb4daa39a9348265996d3bba37c4a172c920db83c01f68')
    manifest = reference(model / 'install.crc', 'c7bfc0af14380a7bdf75a8c00b122732e046f5b578f59ff5bbe37250c555eae1')
    version = reference(source / 'i30_2013.ver', '0c7015aa0ee9295f7fb5c08a85c6465be9157387f074af2506e03e714233f6a9')
    sums, _ = read_archive(archive)
    sizes = {name.encode(): (sums[name]['bytes'], int(sums[name]['crc32'], 16)) for name in ARCHIVE_NAMES}
    section = b''
    lines = []
    for line in ini.splitlines(keepends=True):
        if line.startswith(b'['):
            section = line.strip()
        if line.startswith(b'format=') or (line.startswith(b'install=') and section != b'[app]'):
            line = line.replace(b'=1', b'=0', 1)
        lines.append(line)
    ini = b''.join(lines)
    if a010_return is not None:
        if a010_return not in ('retain118', 'full119', 'factory6pc', 'select12pc', 'r15side11pc','r16side11pc','r17side11pc') or any((retained_return, side_return, a009_stock_return)):
            raise ValueError('Require one exact A010 PC restoration profile')
        retained_return = a010_return in ('retain118','factory6pc','select12pc','r15side11pc','r16side11pc','r17side11pc')
        a009_stock_return = a010_return == 'full119'
    if sum((retained_return, side_return, a009_stock_return)) > 1:
        raise ValueError('Ambiguous return profile')
    if retained_return or side_return or a009_stock_return:
        pins = (('d1289ee35244414ac6e2bd5347fd40698a8a471bcd9634f26bb453c0ac034799',
                 '2ac1f9b3904f0fee97b782bd3521bd42783bb96255ce0ec8e7f14de24a67bc68') if side_return else
                ('7aca5ad4f158c1586fe0a175d312eb6c27a0620c2f3b6bd3d0e754a807fad556',
                 '5bd91cc75275281f541e811fcfadc1ebd0cdbe7834d14a4cb6f8ad2441673404'))
        if a009_stock_return:
            # Original .061 payload only. Preserve credentials, options and user files.
            pins = ('1aaac7c063ce65b480bb67a05e49838aefd0af2026609216efc1b8aa86438bf7',
                    '491ddb63c33d7c83a954a3d3e4096053837f9c85415ed440187bb81578938d61')
        if a010_return=='factory6pc':
            # Closed emulator only. The rollback omits 113 members and cannot
            # serve as a general recovery profile or target an unknown install.
            home=Path('D:/GD13MY-Dev-Interim/Workspace/astra88/A010-factory6pc-PC-HOLD/archive')
            if archive!=home or archive.resolve()!=home or not __debug__:
                raise ValueError('private .061 restore fixture required')
            pins=('ee1b0745ba1dd6d43cdd21bc68463c94a567a39c246d79a257ee47aabd76a658',
                  'af27acdb3db62c03e87182d0c1d9db25835c5c743340898d756e832098511515')
        if a010_return=='select12pc':
            # Separate normal-menu experiment, only the 12 .061 originals
            # changed in the matching 18-member emulator archive.
            home=Path('D:/GD13MY-Dev-Interim/Workspace/astra88/A010-select12pc-PC-HOLD/archive')
            if archive!=home or archive.resolve()!=home or not __debug__:
                raise ValueError('private enhanced .061 rollback fixture required')
            pins=('a8904b983feafc6695b649219fce8656bcda8d89337a75ea92b717a687909db2',
                  '89b6ecf36b84fe6b298c3f28196630356dbb4ebeea9d3fdd10568298e31af8fe')
        if a010_return in ('r15side11pc','r16side11pc','r17side11pc'):
            # Neither R15 nor R16 overwrites OEM RBMedia. Roll back its
            # eleven edited originals and reclaim only seven named NAVI additions.
            home=Path('D:/GD13MY-Dev-Interim/Workspace/astra88/A011-R15-restore11-PC-HOLD/archive')
            if a010_return=='r17side11pc':
                home=home.parents[1]/'A011-R17-restore11-PC-HOLD/archive'
            if a010_return=='r16side11pc':
                home=home.parents[1]/'A011-R16-restore11-PC-HOLD/archive'
            if archive!=home or archive.resolve()!=home or not __debug__:
                raise ValueError('private R15/R16/R17 rollback fixture required')
            pins=('2b0c805689563fb39ab1fbcbd7a66d930687f7cc6e4c5f926e459777285323d2',
                  'cd0ba893cbc284c4e141e4aa45c88bb72fe087c47c136d6c24f5a874b9cf4605')
        for name, pin in zip(ARCHIVE_NAMES, pins, strict=True):
            reference(archive / name, pin)
        if b'[del]' in ini.lower():
            raise ValueError('Unexpected deletion section')
        files = (b'i30aa.exe', b'i30ddraw.dll', b'i30nav.dll', b'i30usb.dll')
        if a010_return:
            # Only the two additional libraries owned by the PC SW bundle.
            files += (b'i30sf9.dll', b'i30lc50.dll')
        if a010_return in ('r15side11pc','r16side11pc','r17side11pc'):
            files += (b'oasisav.gcf',)
        if side_return:
            files += (b'oasNaviGui_lit.gcf',)
        ini = ini.rstrip(b'\r\n') + b'\r\n\r\n[del]\r\ninstall=1\r\nfilecount=%d\r\n' % len(files)
        for i, name in enumerate(files, 1):
            ini += b'File%02d=\\DiskA\\Application\\NAVI\\%s\r\n' % (i, name)
    sizes[b'install.ini'] = len(ini), crc32(ini)
    rows = []
    for line in manifest.split(b'\r\n')[1:]:
        name = line.split(b'\t')[0]
        if name in sizes:
            size, checksum = sizes[name]
            if size > 32 * 1024 * 1024:
                raise ValueError('Multi-block APP archives require per-block CRCs')
            line = b'%s\t%d\t%08x' % (name, size, checksum)
        rows.append(line)
    body = b'\r\n'.join(rows)
    manifest = b'%08x\r\n' % crc32(body) + body
    sizes[b'install.crc'] = len(manifest), crc32(manifest)
    rows = []
    for line in version.split(b'\n'):
        fields = line.split(b'|')
        if fields[0] == b'i30_2013\\GD13MY' and fields[1] in sizes:
            size, checksum = sizes[fields[1]]
            signed = checksum if checksum < 2**31 else checksum - 2**32
            fields[3:5] = str(signed).encode(), str(size).encode()
        rows.append(b'|'.join(fields))
    return {'install.ini': ini, 'install.crc': manifest, 'i30_2013.ver': b'\n'.join(rows)}


def verify_inventory(source, archive, metadata):
    """Check both OEM inventories against the virtual overlay, including the shared map volumes."""
    version = metadata['i30_2013.ver'].decode('ascii').splitlines()
    official_version = (source / 'i30_2013.ver').read_text(encoding='ascii').splitlines()
    rows = [line.split('|') for line in version[1:]]
    official_rows = [line.split('|') for line in official_version[1:]]
    if (version[:1] != official_version[:1] or any(len(row) != 6 for row in rows)
            or [row[:3] + row[5:] for row in rows] != [row[:3] + row[5:] for row in official_rows]):
        raise ValueError('Version inventory entries do not match the original .061 list')

    header, body = metadata['install.crc'].split(b'\n', 1)
    if crc32(body) != int(header, 16):
        raise ValueError('Invalid install.crc body checksum')
    model_rows = [line.split('\t') for line in body.decode('ascii').splitlines()]
    original_manifest = (source / 'GD13MY' / 'install.crc').read_text(encoding='ascii').splitlines()[1:]
    if [row[0] for row in model_rows] != [line.split('\t', 1)[0] for line in original_manifest]:
        raise ValueError('Model inventory entries do not match the original .061 list')

    block_checks = {}
    for location, name, _, crc, size, _ in rows:
        parts = location.split('\\')
        path = source.joinpath(*parts[1:], name)
        is_model = parts[1:] == ['GD13MY']
        if is_model and name in metadata:
            data = metadata[name]
            length, checksum, blocks = len(data), crc32(data), [crc32(data)]
        else:
            content = archive / name if is_model and name in ARCHIVE_NAMES else path
            length, checksum, blocks = 0, 0, []
            with content.open('rb') as stream:
                while block := stream.read(32 * 1024 * 1024):
                    length += len(block)
                    checksum = crc32(block, checksum)
                    blocks.append(crc32(block))
        if length != int(size) or checksum != int(crc) % 2**32:
            raise ValueError(f'Version inventory mismatch: {path}')
        block_checks[path.resolve()] = length, blocks
    for name, size, *crcs in model_rows:
        if block_checks[(source / 'GD13MY' / name).resolve()] != (int(size), [int(c, 16) for c in crcs if c]):
            raise ValueError(f'Model inventory mismatch: {name}')
    if hashlib.md5((source / 'install.exe').read_bytes()).digest() != (source / 'install.md5').read_bytes():
        raise ValueError('Installer MD5 mismatch')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('archive', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    target = validate_output_scope(args.output)
    files = derive(args.source, args.archive)
    verify_inventory(args.source, args.archive, files)
    target.mkdir(parents=True, exist_ok=False)
    for name, data in files.items():
        (target / name).write_bytes(data)
