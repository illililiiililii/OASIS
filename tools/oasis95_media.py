"""Read-only comparison against an externally pinned R17 manifest, never a writer."""
from configparser import ConfigParser
from hashlib import file_digest, sha256
from pathlib import Path
import json
import os
import stat
import sys


PINS = {
    'enhanced': ('01_개선형_R17', 'aeaf2de056fe9bf8d9f5132ec3e66d8600a429f034ca0fd3d7cb62ef3365aebb'),
    'restore': ('03_개선형대응_순정복원', '4b034331585768b54755528c3f98181478e89129c352f5d30010cae5acd46be2'),
}
MODELS = ('GD13MY', 'GD', 'GD14MY')
COMPONENTS = ('app', 'acc', 'map', 'bsp', 'micom', 'bluetooth')


def require(cond):
    if not cond:
        raise ValueError('STOP')


def checked(p):
    s = p.lstat()
    require(not p.is_symlink() and p.resolve(strict=True) == p)
    require(not getattr(s, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    return s


def tree(root, names):
    # Reject even empty foreign directories without enumerating their contents.
    require(stat.S_ISDIR(checked(root).st_mode))
    folders = {p.split('/')[0] for p in names if '/' in p}
    paths = {}
    def scan(folder, nested=False):
        for path in folder.iterdir():
            name = path.relative_to(root).as_posix().casefold()
            s = checked(path)
            require(name not in paths)
            paths[name] = path
            if stat.S_ISDIR(s.st_mode):
                require(not nested and name in folders)
                scan(path, True)
            else:
                require(stat.S_ISREG(s.st_mode) and name in names)
    scan(root)
    require(set(paths) == folders | set(names))
    return paths


def profile(data):
    cfg = ConfigParser(interpolation=None)
    cfg.read_string(data.decode('utf-8-sig'))
    def on(section, item):
        flag = cfg.getint(section, item)
        require(flag in (0, 1))
        return flag
    return dict(install=[k for k in COMPONENTS if on(k, 'install')],
                format=[k for k in COMPONENTS[:3] if on(k, 'format')],
                partition=on('option', 'partitioning'),
                delete=cfg.getint('del', 'filecount') if cfg.has_section('del') and on('del', 'install') else 0)


def audit(kit, role, medium=None):
    folder, pin = PINS[role]
    source = kit / folder
    manifest = source / 'manifest.json'
    require(stat.S_ISREG(checked(manifest).st_mode))
    meta = manifest.read_bytes()
    require(sha256(meta).hexdigest() == pin)
    rows = json.loads(meta)['files']
    require(len(rows) == 44)
    root = source/'USB' if medium is None else medium
    require(medium is None or not root.samefile(source/'USB'))
    files = tree(root, rows)
    states = {}
    for name, row in sorted(rows.items()):
        p = files[name]
        s = checked(p)
        require(s.st_size == row['bytes'] and (medium is None or s.st_nlink == 1))
        with p.open('rb') as f:
            require(os.path.samestat(s, os.fstat(f.fileno())))
            if name.endswith('/install.ini'):
                data = f.read()
                digest = sha256(data).hexdigest()
                states[p.parent.name.upper()] = profile(data)
            else:
                digest = file_digest(f, 'sha256').hexdigest()
        after = checked(p)
        require(digest == row['sha256'] and os.path.samestat(s, after)
                and (s.st_size, s.st_mtime_ns) == (after.st_size, after.st_mtime_ns))
    require(tree(root, rows) == files and manifest.read_bytes() == meta)
    require(set(states) == set(MODELS))
    require(states['GD13MY'] == dict(install=['app'], format=[], partition=0,
                                      delete=7 if role == 'restore' else 0))
    return dict(revision='A011-R17', role=role, compared_files=len(rows),
                bytes=sum(r['bytes'] for r in rows.values()), sha256=pin, profiles=states,
                unsafe_other_models=[m for m in MODELS[1:] if states[m] != states['GD13MY']],
                external_comparison=medium is not None, physical_model_verified=False,
                installation='HOLD')


if __name__ == '__main__':
    try:
        import ctypes
        kit = Path(__file__).absolute().parent
        require(os.name == 'nt' and ctypes.windll.kernel32.GetDriveTypeW(kit.anchor) == 3)
        role, *args = sys.argv[1:]
        other = None
        if args:
            option, drive = args
            require(option == '--compare-removable' and len(drive) == 3)
            other = Path(drive)
            require(other.anchor == drive and drive[1:] == ':\\' and drive[0] in 'DEFGHIJKLMNOPQRSTUVWXYZ'
                    and ctypes.windll.kernel32.GetDriveTypeW(drive) == 2)
        print(json.dumps(audit(kit, role, other), indent=2))
    except (ValueError, OSError, KeyError, RuntimeError):
        sys.exit('STOP - wrong medium, role, structure or content. Do not install.')
