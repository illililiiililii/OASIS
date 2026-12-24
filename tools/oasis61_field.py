"""Read a manually copied Gate 0 folder. No device access, network or execution."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import zlib

from gates48_review import review


LOG = 'gate0_probe.log'
LCD = ('before.png', 'after.png')
ACTIVE = r'REG Drivers\Active'
BUILTIN = r'REG Drivers\BuiltIn'
BUILTIN_KEYS = {
    'musbotg': 'musbotg.dll', 'ndis': 'ndis.dll',
    'ndisuio': 'ndisuio.dll', 'ethman': 'ethman.dll',
}
ACTIVE_KEYS = {
    'musb_hcd': ('hcd', r'drivers\builtin\musbotg\hcd'),
    'musbotg': ('otg', r'drivers\builtin\musbotg'),
    'ndis': ('nds', r'drivers\builtin\ndis'),
    'ndisuio': ('uio', r'drivers\builtin\ndisuio'),
    'ethman': ('etm', r'drivers\builtin\ethman'),
}
HOLD = {'installation': 'HOLD', 'remote_execution': 'HOLD', 'short_in': 'not_measured'}


def _nodes(group):
    seen = set()
    for line in group:
        if line in ('REG_ENUM_INCOMPLETE', 'REG_LIMIT'):
            continue
        head, key, *pairs = line.lower().split(' ')
        if head != 'node' or not key or key in seen or len(seen) >= 256:
            raise ValueError('driver node')
        seen.add(key)
        fields = {}
        for pair in pairs:
            k, sep, v = pair.partition('=')
            if not sep or k not in ('name', 'key', 'dll', 'prefix', 'index', 'order') or k in fields:
                raise ValueError('driver field')
            fields[k] = v
        yield key, fields


def analyze(data):
    """Extend the original Gate 0 checks with exact .061 registry observations."""
    result = review(data)
    result.pop('sha256', None)  # no unique source fingerprint in exported results
    result.update(HOLD)
    if result['status'] == 'STOP':
        return result
    lines = data.decode('ascii').splitlines()
    start, = [i for i, s in enumerate(lines) if s.startswith('SNAPSHOT ')]
    end, = [i for i, s in enumerate(lines) if s.startswith('BEFORE_APP_SCAN ')]
    a, = [i for i, s in enumerate(lines) if s in (ACTIVE, ACTIVE+' unavailable')]
    b, = [i for i, s in enumerate(lines) if s in (BUILTIN, BUILTIN+' unavailable')]
    if not start < a < b < end:
        raise ValueError('driver order')
    tail = next((i for i in range(b+1, end) if lines[i].startswith(('STORE ', 'VOLUME '))), end)
    warnings = result['flags']
    active = list(_nodes(lines[a+1:b]))
    builtin = dict(_nodes(lines[b+1:tail]))
    if ((lines[a] != ACTIVE and active) or (lines[b] != BUILTIN and builtin)
            or any(not a < i < tail for i,s in enumerate(lines) if s.startswith('NODE '))):
        raise ValueError('driver section')
    if not active or not builtin or any(s in ('REG_LIMIT','REG_ENUM_INCOMPLETE') for s in lines):
        warnings.append('driver_inventory_incomplete')
    observed = set()
    disks = []
    names = Counter()
    for _, fields in active:
        key = fields.get('key', '').removeprefix('\\')
        name = fields.get('name', '')
        names[name] += 1
        for label, (prefix, expected) in ACTIVE_KEYS.items():
            if key == expected and re.fullmatch(prefix+r'[0-9]+:', name):
                observed.add(label)
        if (re.fullmatch(r'dsk[0-9]+:', name) and
                re.fullmatch(r'drivers\\usb\\clientdrivers\\mass_storage_class(?:\\[0-9]+)*', key)):
            disks.append(name)
    if 'musb_hcd' not in observed:
        warnings.append('musb_hcd_not_observed')
    stores = {}
    store_count = Counter()
    mounts = {}
    for row in lines[tail:end]:
        fields = row.lower().split()
        if fields[:1] == ['store'] and len(fields) > 2:
            stores[fields[1]] = fields[2]
            store_count[fields[1]] += 1
        elif fields[:1] == ['volume'] and len(fields) > 2 and re.fullmatch(r'dsk[0-9]+:', fields[2]):
            if fields[1] in mounts:
                raise ValueError('duplicate mount')
            mounts[fields[1]] = fields[2]
    usb = mounts.get('\\diskb\\')
    linked = bool(usb and names[usb] == 1 and usb in disks and store_count[usb] == 1 and
                  stores.get(usb) == 'usbhdprofile' and mounts.get('\\diska\\') and
                  list(mounts.values()).count(usb) == 1)
    if not linked:
        warnings.append('usb_diskb_link_unconfirmed')
    # The UFN registration is on PDCI. It is not a second role of the HCD port.
    pdci = builtin.get('pdci', {})
    function_nodes = [f for _, f in active if
                      f.get('key', '').removeprefix('\\') == r'drivers\builtin\pdci'
                      and re.fullmatch(r'ufn[0-9]+:', f.get('name', ''))]
    result['driver_evidence'] = dict(
        isp1582_registered=pdci.get('dll')=='isp1582function.dll' and pdci.get('prefix')=='ufn',
        pdci_active_nodes=len(function_nodes), physical_connector='unverified',
        active_matches=sorted(observed),
        registered_dll_matches=[k for k, v in BUILTIN_KEYS.items() if builtin.get(k, {}).get('dll') == v],
        usb_storage_nodes=len(disks), usb_diskb_link=linked,
        untested=['usb_hub','hid_input','wifi_adapter','wzc','vbus','aoa','remote_execution'])
    return result


def _local(folder):
    folder = Path(folder)
    if '..' in folder.parts or (os.name == 'nt' and (
            str(folder).startswith(('\\','/')) or (folder.drive and not folder.is_absolute())
            or any(':' in part for part in folder.parts if part != folder.anchor))):
        raise ValueError('local copies only')
    path = folder.absolute()
    if os.name == 'nt':
        from ctypes import windll
        if not re.fullmatch(r'[a-zA-Z]:\\',path.anchor) or windll.kernel32.GetDriveTypeW(path.anchor) != 3:
            raise ValueError('local fixed drive required')
    for item in (*reversed(path.parents), path):
        _regular(item, directory=True)
    return path


def _regular(path, *, directory=False):
    info = path.lstat()
    if (not (stat.S_ISDIR if directory else stat.S_ISREG)(info.st_mode)
            or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or (not directory and info.st_nlink != 1)):
        raise ValueError('invalid file type')
    return info


def _read(path):
    limit = 1_048_576 if path.name == LOG else 2_000_000
    info = _regular(path)
    if not 0 < info.st_size <= limit:
        raise ValueError('size')
    with path.open('rb') as f:
        data = f.read(limit+1)
        if len(data) != info.st_size or not os.path.samestat(info, os.fstat(f.fileno())):
            raise ValueError('changed file')
    return data


def _png(data):
    # Only the simple, single-frame format produced by the CE capture tool.
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('PNG signature')
    index = 8
    count = 0
    header = struct.pack('>IIBBBBB', 800,480,8,2,0,0,0)
    compressed = bytearray()
    while index+12 <= len(data) and count < 128:
        n = int.from_bytes(data[index:index+4], 'big')
        tag = data[index+4:index+8]
        end = index+12+n
        if end > len(data) or zlib.crc32(data[index+4:end-4]) != int.from_bytes(data[end-4:end],'big'):
            raise ValueError('PNG chunk')
        if not count:
            if tag != b'IHDR' or data[index+8:end-4] != header:
                raise ValueError('expected 800x480 RGB8')
        elif tag == b'IEND' and count >= 2 and n == 0 and end == len(data):
            decoder = zlib.decompressobj()
            stride = 1 + 800 * 3
            raw = decoder.decompress(compressed, stride * 480 + 1)
            if (not decoder.eof or decoder.unused_data or len(raw) != stride * 480
                    or max(raw[::stride]) > 4):
                raise ValueError('PNG payload')
            return
        elif tag == b'IDAT':
            compressed.extend(data[index+8:end-4])
        else:
            raise ValueError('extra PNG data')
        index = end
        count += 1
    raise ValueError('incomplete PNG')


def _names(folder):
    names = set()
    for entry in folder.iterdir():
        if entry.name not in (LOG, *LCD):
            raise ValueError('unexpected item')
        names.add(entry.name)
    if names not in ({LOG}, {LOG, *LCD}):
        raise ValueError('incomplete set')
    return names


def inspect(folder, copy=None):
    folder = _local(folder)
    data = _read(folder/LOG)
    result = analyze(data)
    if result['status'] == 'STOP':
        return result  # no other file access after the marker
    names = _names(folder)
    original = {LOG: data}
    if 'before.png' in names:
        for name in LCD:
            original[name] = _read(folder/name)
            _png(original[name])
    if copy is not None:
        duplicate = _local(copy)
        if folder.samefile(duplicate) or _names(duplicate) != names or any(
                _read(duplicate/n) != original[n] for n in names):
            raise ValueError('copy mismatch')
    result['copy_checked'] = copy is not None
    if 'before.png' in names:
        from oasis60_station import compare
        result['changed_pixels'] = compare(*(folder/n for n in LCD))
    if _names(folder) != names or any(_read(folder/n) != original[n] for n in names):
        raise ValueError('unstable source')
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path)
    p.add_argument('--copy', type=Path)
    args = p.parse_args(argv)
    try:
        result = inspect(args.folder, args.copy)
    except (OSError, ValueError, AssertionError, RuntimeError, OverflowError, LookupError, TypeError, zlib.error):
        print(json.dumps(dict(HOLD, status='invalid_or_mismatched_copy')))
        return 1
    print(json.dumps(result, indent=2))
    return 3 if result['status']=='STOP' else 2 if result['flags'] else 0


if __name__ == '__main__':
    sys.exit(main())
