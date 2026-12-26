"""Read-only Gate0 comparison for a Windows-mounted FAT32 removable disk.

The offline kit still has to pass the original strict validator. Only an
independently pinned pair of Windows metadata files is allowed on the medium.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat

import oasis77_field as field

SVI = 'System Volume Information'


def checked(path, directory):
    meta = path.lstat()
    if getattr(meta, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError('redirected path')
    if directory:
        if not stat.S_ISDIR(meta.st_mode):
            raise ValueError('expected directory')
    elif not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1 or meta.st_size > 4 << 20:
        raise ValueError('unexpected file')
    return meta


def verify(root, source, system_pins):
    if set(system_pins) != {'WPSettings.dat', 'IndexerVolumeGuid'}:
        raise ValueError('invalid local reference')
    expected = field.check(source, 'Gate0')['files']
    checked(root, True)
    entries = sorted(x.name for x in root.iterdir())
    if entries != ['OASIS43', SVI]:
        raise ValueError('unexpected root')
    folder = root / SVI
    meta = checked(folder, True)
    if hasattr(meta,'st_file_attributes') and meta.st_file_attributes & 6 != 6:
        raise ValueError('missing system and hidden flags')
    if sorted(x.name for x in folder.iterdir()) != sorted(system_pins):
        raise ValueError('unreviewed system content')
    for name, size in [('WPSettings.dat', 12), ('IndexerVolumeGuid', 76)]:
        path = folder / name
        if checked(path, False).st_size != size:
            raise ValueError('system metadata size')
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != system_pins[name]:
            raise ValueError('system metadata changed')
        if size == 12 and data[:4] != size.to_bytes(4, 'little'):
            raise ValueError('WPSettings header')
        if size == 76 and not re.fullmatch(
                r'\{[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}\}',
                data.decode('utf-16le'), re.I | re.ASCII):
            raise ValueError('index metadata')
    checked(root/'OASIS43', True)
    found = {}
    for p in (root/'OASIS43').iterdir():
        key = 'oasis43/'+p.name.lower()
        if not p.name.isascii() or key in found or key not in expected:
            raise ValueError('unknown diagnostic entry')
        checked(p, False)
        found[key] = hashlib.sha256(p.read_bytes()).hexdigest()
    if found != expected:
        raise ValueError('missing or changed Gate0 file')
    return dict(profile='Gate0', matched=len(found), windows_metadata=2, installation='HOLD')


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('letter', type=str.upper)
    parser.add_argument('reference', type=Path)
    args = parser.parse_args()
    if not re.fullmatch('[A-Z]',args.letter):
        parser.error('single Windows drive letter required')
    root = Path(args.letter+':/')
    if root.drive == args.reference.resolve().drive:
        parser.error('independent local reference required')
    pins = json.loads(args.reference.read_bytes())
    print(json.dumps(verify(root,field.TARGET/'Gate0'/'USB',pins)))
