"""Read-only verification of copied diagnostics. Never mount, clean or prepare a drive."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from stat import FILE_ATTRIBUTE_REPARSE_POINT, S_ISDIR, S_ISREG
from zipfile import ZipFile

WORK = Path(__file__).resolve().parents[2]/'Workspace'
ROOT = WORK/'astra44'
OLD = WORK/'astra43/kit43/USB'
SW = '9c3fdf34ebc9c6221d74e2507dacb8cb83ca3453e378fe9f06afdad2e1648efc'
PROFILES = {
    'gate0': ['gate0_probe.exe','gate0_probe.log','BearSSL.txt'],
    'sw': ['sw_decode_bench.exe','sw_decode_bench.log','h264bsd.txt','FFmpeg-LGPL.txt'],
    'dry': ['stock_dmb_dsp_probe.exe','stock_dmb_dsp_probe.log'],
}
PROFILES['all'] = sum(PROFILES.values(), [])


def expected(profile, mode='short'):
    source = Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis43/audit.json'
    data = json.loads(source.read_bytes())['kit']['files']
    pins = {}
    for name in PROFILES[profile]:
        key = 'oasis43/'+name.lower()
        pins[key] = SW if name.endswith('bench.exe') else data[key]['sha256']
    if mode != 'short':
        if profile != 'sw' or mode not in ('mid','long'):
            raise ValueError('Duration markers allowed on the isolated SW profile only')
        pins['oasis43/'+mode+'.run'] = sha256(b'').hexdigest()
    return pins


def validate(base, profile, mode='short'):
    return validate_pins(base,expected(profile,mode))


def validate_pins(base,pins):
    found = {}

    def record(name, size, get_bytes):
        key = name.casefold()
        if not name.isascii() or key not in pins or key in found or size > 4<<20:
            raise ValueError('Unexpected, duplicate or oversized entry: '+name)
        digest = sha256(get_bytes()).hexdigest()
        if digest != pins[key]:
            raise ValueError('Modified entry: '+name)
        found[key] = digest

    def check_path(path):
        meta = path.lstat()
        if path.is_symlink() or getattr(meta,'st_file_attributes',0)&FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError('Redirected path')
        return meta

    if S_ISDIR(check_path(base).st_mode):
        entries = list(base.iterdir())
        if len(entries)!=1 or entries[0].name.lower()!='oasis43' or not S_ISDIR(check_path(entries[0]).st_mode):
            raise ValueError('Only one OASIS43 directory allowed at root')
        for p in entries[0].iterdir():
            meta = check_path(p)
            if not S_ISREG(meta.st_mode) or meta.st_nlink!=1:
                raise ValueError('Unexpected directory, link or device')
            record(p.relative_to(base).as_posix(),meta.st_size,p.read_bytes)
    else:
        if not base.is_file() or base.suffix.lower()!='.zip':
            raise ValueError('Expected a directory or ZIP')
        with ZipFile(base) as archive:
            for item in archive.infolist():
                if not S_ISREG(item.external_attr>>16) and (item.external_attr>>16)&0o170000:
                    raise ValueError('Archive link or special entry')
                record(item.filename,item.file_size,lambda:archive.read(item))
    if pins!=found:
        raise ValueError('Missing files or wrong profile')
    return found


def package(profile):
    """Create only a fresh, local archive in the fixed lab folder."""
    target = ROOT/('OASIS44-'+profile+'-HOLD.zip')
    with ZipFile(target,'x',8) as z:
        for name in PROFILES[profile]:
            origin = ROOT/'verified' if name.endswith('bench.exe') else OLD/'OASIS43'
            z.write(origin/name,'OASIS43/'+name)
    validate(target,profile)
    return sha256(target.read_bytes()).hexdigest()


if __name__=='__main__':
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('profile',choices=PROFILES)
    ap.add_argument('tree_or_zip',type=Path)
    ap.add_argument('--mode', choices=['short','mid','long'],default='short')
    args=ap.parse_args()
    print(json.dumps(validate(args.tree_or_zip,args.profile,args.mode),indent=2))
