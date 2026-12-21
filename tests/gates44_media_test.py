"""Reject extra root entries and nested triggers even with a valid diagnostic."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from gates44_media import ROOT, validate


def reject(item):
    try:
        validate(item,'gate0')
    except ValueError:
        return
    raise AssertionError(item)


def main():
    z=ROOT/'OASIS44-gate0-HOLD.zip'
    expected=validate(z,'gate0')
    with TemporaryDirectory(dir=ROOT) as scratch:
        base=Path(scratch)
        tree=base/'USB'
        with ZipFile(z) as src:
            src.extractall(tree)
        assert expected==validate(tree,'gate0')
        for index,key in enumerate(('install.exe','INSTALL.A','autorun.inf','GD13MY/install.ini',
                                    'OASIS43/AVNRecovery.exe','i30_2013.ver','OASIS43/LONG.RUN',
                                    'OASIS43/../install.exe','OASIS43/GATE0_PROBE.EXE')):
            bad=base/f'{index}.zip'
            with ZipFile(z) as src, ZipFile(bad,'x') as tmp:
                for name in src.namelist():
                    tmp.writestr(name,src.read(name))
                tmp.writestr(key,b'')
            reject(bad)
        (tree/'OASIS43/gate0_probe.log').write_bytes(b'changed')
        reject(tree)
        (tree/'install.exe').write_bytes(b'')
        reject(tree)
    print('Gate 0 clean archive/tree accepted, 11 negative cases rejected')


if __name__=='__main__':
    if not __debug__:raise ValueError()
    main()
