"""Prepare and recheck local GD13MY HOLD media without writing to a device."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from pyfatfs.PyFatFS import PyFatBytesIOFS

from build_gd13my_bench_metadata import derive, verify_inventory
from gd13my_shell_recovery_usb import PROBE_NAME, STOCK_FILES, shell_probe_usb, usb_partition_offset


GIB = 1 << 30
INSTALL_FILES = ('i30_2013.ver', 'APP.hdr', 'APP.spd.000', 'install.ini', 'install.crc')
# Exact routing files from the native TFAT16 shell-recovery run.
RECOVERY_OVERRIDES = {
    '/i30_2013.ver': (2217, 'f0a8e8e5ad2e12b70c2a8fb1fb30147a90c40f421456702c1aafcda09ab631b0'),
    '/install.ini': (2497, 'a433cacf6273bdd26af2dd1aff22ebd821b73d35f8c217f600ba615db0b9c3de'),
    '/install.crc': (1107, '66a1881b46d58bf9a37a3930d7aeb228e2e2f201a78c7cce7916bc5f95a629cb'),
}


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def host_files(tree):
    if not tree.is_dir():
        raise ValueError(f'Media directory is unavailable: {tree}')
    files = {}
    for source in sorted(tree.rglob('*')):
        if source.is_symlink() or getattr(source, 'is_junction', lambda: False)():
            raise ValueError(f'Media contains a link: {source}')
        if source.is_file():
            relative = source.relative_to(tree).as_posix()
            key = relative.casefold()
            if key in files:
                raise ValueError(f'Case-insensitive duplicate on media: {relative}')
            files[key] = source
    return files


def inventory(tree):
    return {key: {'bytes': path.stat().st_size, 'sha256': digest(path)}
            for key, path in host_files(tree).items()}


def verify_copy(tree, expected):
    actual = inventory(tree)
    if actual != expected:
        changed = sorted(key for key in actual.keys() | expected.keys() if actual.get(key) != expected.get(key))
        raise ValueError('Media contents differ: ' + ', '.join(changed))
    return len(actual)


def verify_pinned_manifest(raw, mode, expected_sha256):
    """Check one separately pinned HOLD inventory before reading a USB tree."""
    if not re.fullmatch(r'[0-9a-fA-F]{64}', expected_sha256):
        raise ValueError('Expected the independently recorded manifest SHA-256')
    if sha256(raw).hexdigest() != expected_sha256.lower():
        raise ValueError('HOLD manifest SHA-256 mismatch')
    if mode not in ('install', 'recovery'):
        raise ValueError('Unknown HOLD media role')
    manifest = json.loads(raw)
    if not isinstance(manifest, dict) or (
        manifest.get('model'), manifest.get('mode'), manifest.get('installation_status')
    ) != ('GD13MY.KOR.SOP.00.061', mode, 'HOLD'):
        raise ValueError('HOLD media model, role or installation status mismatch')
    files = manifest.get('files')
    expected_count = 44 if mode == 'install' else 57
    required = {'install.exe', 'gd13my/app.hdr', 'gd13my/app.spd.000', 'gd13my/install.ini'}
    if mode == 'recovery':
        required |= {'app.hdr', 'app.spd.000', PROBE_NAME.lstrip('/').casefold()}
    if not isinstance(files, dict) or len(files) != expected_count or not required <= files.keys():
        raise ValueError('Incomplete HOLD inventory for selected media role')
    if mode == 'install' and (files.keys() & {'app.hdr', 'app.spd.000', PROBE_NAME.lstrip('/').casefold()}):
        raise ValueError('Recovery entries are present in installation inventory')
    return files


def copy_stream(stream, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('xb') as output:
        shutil.copyfileobj(stream, output, 1 << 20)


def recovery_expected(stock):
    expected = dict(stock)
    for path, row in stock.items():
        if path.startswith('gd13my/'):
            expected[path.split('/', 1)[1]] = row
    for path, (size, value) in RECOVERY_OVERRIDES.items():
        for key in ([path[1:]] if path == '/i30_2013.ver' else [path[1:], 'gd13my' + path]):
            expected[key] = {'bytes': size, 'sha256': value}
    return expected


def stage_recovery(usb, stock, rescue, compiler, scratch):
    with rescue.open('rb') as source:
        offset = usb_partition_offset(source)
        fixture, probe = shell_probe_usb(source, compiler, scratch)
        expected = recovery_expected(stock)
        with PyFatBytesIOFS(fixture, offset=offset, preserve_case=True) as fs:
            paths = list(fs.walk.files('/'))
            actual_keys = {name.lstrip('/').casefold() for name in paths}
            if len(paths) != len(actual_keys) or actual_keys != expected.keys() | {PROBE_NAME[1:].casefold()}:
                raise ValueError('Recovery fixture differs from the known OEM file layout')
            for name in paths:
                relative = PurePosixPath(name.lstrip('/'))
                if any(part in ('.', '..') or ':' in part or '\\' in part for part in relative.parts):
                    raise ValueError(f'Invalid recovery media path: {name}')
                if name.casefold() == PROBE_NAME.casefold():
                    expected[PROBE_NAME[1:].casefold()] = {
                        'bytes': fs.getsize(name), 'sha256': probe['sha256'],
                    }
                with fs.openbin(name, 'r') as stream:
                    copy_stream(stream, usb.joinpath(*relative.parts))
    return expected


def stage_install(usb, official, stock, candidate, scratch, *, retained_return=False, side_return=False, a010_return=None, pc_maps88=None):
    expected = dict(stock)
    sources = host_files(official)
    for name in INSTALL_FILES:
        key = name.casefold() if name == 'i30_2013.ver' else 'gd13my/' + name.casefold()
        source = candidate / name
        expected[key] = {'bytes': source.stat().st_size, 'sha256': digest(source)}
        sources[key] = source
    metadata = derive(official, candidate, retained_return=retained_return, side_return=side_return, a010_return=a010_return)
    if any((candidate / name).read_bytes() != content for name, content in metadata.items()):
        raise ValueError('Candidate media metadata differs from the deterministic APP-only inventory')
    verify_inventory(official, candidate, metadata)
    # The ROM-audited OEM ARM code validates the archive and sees APP as the
    # only selected component. The original installer and MD5 stay on media.
    audit = scratch / 'oem-gate.json'
    with audit.open('xb') as output:
        subprocess.run([
            sys.executable, str(Path(__file__).with_name('verify_gd13my_oem_gate.py')),
            '--source', str(official), '--candidate', str(candidate),
            '--candidate-manifest', str(candidate / 'install.crc'),
        ], stdout=output, check=True)
    for key, source in sources.items():
        relative = host_path_for_install(key, source, official)
        if pc_maps88 and key in {f'common/map.spd.{i:03}' for i in range(3)}:
            from stat import FILE_ATTRIBUTE_READONLY
            home=Path('D:/GD13MY-Dev-Interim/Workspace/astra88')
            shared=pc_maps88/relative.name
            if (pc_maps88!=home/'A010-full119-PC-HOLD/USB/COMMON' or usb.parent.parent!=home
                    or shared.resolve()!=shared or usb.resolve()!=usb or not usb.is_dir()
                    or not (shared.stat().st_file_attributes & FILE_ATTRIBUTE_READONLY)
                    or digest(shared)!=expected[key]['sha256']):
                raise ValueError('Require immutable, exact, private benchmark maps')
            target=usb/relative
            target.parent.mkdir(parents=True,exist_ok=True)
            if target.parent.resolve()!=target.parent:
                raise ValueError('Refusing redirected virtual map')
            target.hardlink_to(shared)
            continue
        with source.open('rb') as stream:
            copy_stream(stream, usb / relative)
    return expected


def host_path_for_install(key, source, official):
    if source.is_relative_to(official):
        return source.relative_to(official)
    return Path('GD13MY') / source.name if key.startswith('gd13my/') else Path(source.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    for name in ('install', 'recovery'):
        mode = modes.add_parser(name)
        mode.add_argument('official', type=Path)
        mode.add_argument('output', type=Path, help='New local directory, with the HOLD manifest outside USB/')
        if name == 'install':
            mode.add_argument('candidate', type=Path)
        else:
            mode.add_argument('rescue_image', type=Path)
            mode.add_argument('compiler', type=Path)
    check = modes.add_parser('check')
    check.add_argument('manifest', type=Path)
    check.add_argument('usb_directory', type=Path)
    check.add_argument('--expect-mode', choices=('install', 'recovery'))
    check.add_argument('--manifest-sha256', help='Independently recorded hash of the off-media HOLD manifest')
    args = parser.parse_args()
    if args.mode == 'check':
        if bool(args.expect_mode) != bool(args.manifest_sha256):
            parser.error('Specify --expect-mode and --manifest-sha256 together')
        raw = args.manifest.read_bytes()
        if args.expect_mode:
            expected = verify_pinned_manifest(raw, args.expect_mode, args.manifest_sha256)
            print(json.dumps({'mode': args.expect_mode, 'files_verified': verify_copy(args.usb_directory, expected),
                              'installation_status': 'HOLD'}))
        else:
            expected = json.loads(raw)['files']
            print(json.dumps({'files_verified': verify_copy(args.usb_directory, expected)}))
        return

    official = args.official.resolve(strict=True)
    target = args.output.resolve()
    if target.exists() or target.is_relative_to(official):
        parser.error('Stage into a new directory outside the official source tree')
    stock = inventory(official)
    if len(stock) != 44 or any(stock.get(key[1:], {}).get('sha256') != sha
                               for key, sha in STOCK_FILES.items()):
        raise ValueError('Expected the original GD13MY OEM update tree')
    expected_bytes = sum(row['bytes'] for row in stock.values())
    if args.mode == 'recovery':
        expected_bytes += sum(row['bytes'] for key, row in stock.items() if key.startswith('gd13my/'))
    else:
        args.candidate = args.candidate.resolve(strict=True)
        if target.is_relative_to(args.candidate):
            parser.error('Stage outside the candidate source tree')
        expected_bytes += sum((args.candidate / name).stat().st_size for name in INSTALL_FILES)
    reserve = 8 * GIB if target.drive.casefold() == 'd:' else 0
    if shutil.disk_usage(target.parent).free < expected_bytes + reserve + 16 * 1024 * 1024:
        raise ValueError('Insufficient local space for staging while preserving the disk reserve')

    with TemporaryDirectory(dir=target.parent) as staging:
        work = Path(staging)
        bundle = work / 'bundle'
        usb = bundle / 'USB'
        usb.mkdir(parents=True)
        if args.mode == 'install':
            expected = stage_install(usb, official, stock, args.candidate, work)
            (work / 'oem-gate.json').replace(bundle / 'oem-gate.json')
        else:
            expected = stage_recovery(usb, stock, args.rescue_image, args.compiler.resolve(strict=True), work)
        count = verify_copy(usb, expected)
        manifest = {'model': 'GD13MY.KOR.SOP.00.061', 'mode': args.mode,
                    'installation_status': 'HOLD', 'files': expected}
        (bundle / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
        bundle.rename(target)
    print(json.dumps({'mode': args.mode, 'files_verified': count, 'installation_status': 'HOLD'}))


if __name__ == '__main__':
    main()
