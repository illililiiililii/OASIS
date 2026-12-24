"""Read-only PC checks for the preserved OASIS 77 kits and local map aliases."""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
from oasis77_field import TARGET, WORK, KITS, check
from oasis61_field import _local, _regular


def kits():
    pins=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis77/kit.json'
    expected=json.loads(pins.read_bytes())
    for profile,(archive,digest) in KITS.items():
        root=_local(TARGET/profile)
        if {p.name for p in root.iterdir()}!={'USB',archive.name}:raise ValueError('kit contents')
        zipfile=root/archive.name
        _regular(zipfile)
        media=_local(root/'USB')
        if hashlib.sha256(zipfile.read_bytes()).hexdigest()!=digest:
            raise ValueError('archive digest')
        if dict(check(media,profile),archive=digest)!=expected[profile]:
            raise ValueError('kit drift')
    return {name:len(expected[name]['files']) for name in KITS}


def map_audit():
    audit=json.loads((WORK/'astra77/review77.json').read_bytes())
    dirs=('oasis29/clean-inventory/USB/USB/COMMON','oasis29/explorer-2/USB/USB/COMMON',
          'first-vehicle-sol-061/APP-LESS-CHECK-HOLD/MEDIA-ROOT/USB/COMMON')
    if len(audit)!=9:raise ValueError('group count')
    size=0
    for n in range(3):
        files=[_local(WORK/sub)/f'MAP.spd.{n:03}' for sub in dirs]
        def shape(path):
            st=path.lstat()
            if (not stat.S_ISREG(st.st_mode) or st.st_nlink!=3 or
                not st.st_file_attributes & stat.FILE_ATTRIBUTE_READONLY or
                st.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT):
                raise ValueError('map attributes')
            return st.st_dev,st.st_ino,st.st_mtime_ns,st.st_size
        identity=shape(files[0])
        with files[0].open('rb') as f:
            if not os.path.samestat(os.fstat(f.fileno()),files[0].lstat()):raise ValueError('path change')
            h=hashlib.file_digest(f,'sha256').hexdigest()
        for p in files:
            if (shape(p)!=identity or audit[str(p)]['hash']!=h or
                    audit[str(p)]['bytes']!=identity[-1]):
                raise ValueError('map link or contents changed')
        size+=identity[-1]
    return dict(groups=3,links=9,unique_bytes=size)


if __name__=='__main__':
    try:
        if not __debug__ or sys.argv[1:] not in ([],['--maps']):raise ValueError('mode')
        result=dict(installation='HOLD',vehicle='HOLD',kits=kits())
        if sys.argv[1:]:result.update(maps=map_audit())
        print(json.dumps(result))
    except (AssertionError,ValueError,KeyError,RuntimeError,OSError):
        print('STOP: local kit or map inspection failed. Installation HOLD.')
        sys.exit(1)
