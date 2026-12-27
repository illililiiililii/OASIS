"""Local staging and read-only evidence checks. No device execution or flashing."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import gates46_media as sw
import gates47_media as gate
import oasis61_field as evidence

WORK = gate.WORK
TARGET = WORK/'astra77'/'Field77'
KITS = {
    'Gate0': (gate.ROOT/'field47/OASIS47-gate0_probe-HOLD.zip',
              '6a125e88acdbe6bf04638c11cb17fb70d1c1459db9ddcd3a5dd5037a628af698'),
    'SW': (sw.ARCHIVE, 'cd71a8cee836c6d8be7b1234154691aa518cc02510739a6e4424c1cb192b433a'),
}
LAB = {
    'A009': ('astra42/A009-PC-ONLY-HOLD','b4163cfd2a6e271e9a96daf65936dce0d5c76100fd024951b6b9e44fa5021dff'),
    'retain118': ('accel10/RETURN-FOUR-NOT-FOR-USB','e5ab4578c99d91d520b8dbdc0301c576b8a456bd44e8ab6f0291dd8523e54167'),
    'return119': ('astra46/APP-return45-PC-HOLD','9e92be8224e7870642b40062c043ddc342a85c5af135ee7e50984f07392fa371'),
}


def check(root, profile):
    if not root.is_dir():
        raise ValueError('directory required')
    pins = gate.validate(root,'gate0_probe') if profile == 'Gate0' else sw.validate(root)
    return dict(profile=profile, files=pins, installation='HOLD')


def stage():
    evidence._local(TARGET.parent)
    TARGET.mkdir()
    result = {}
    for profile,(archive,pin) in KITS.items():
        if sha256(archive.read_bytes()).hexdigest()!=pin:
            raise ValueError('unreviewed archive')
        root=TARGET/profile
        root.mkdir()
        copy=root/archive.name
        with copy.open('xb') as output:
            output.write(archive.read_bytes())
        if sha256(copy.read_bytes()).hexdigest()!=pin:
            raise ValueError('copy mismatch')
        if profile=='Gate0':
            gate.validate(copy,'gate0_probe')
        else:
            sw.validate(copy)
        media=root/'USB'
        with ZipFile(copy) as z:
            z.extractall(media)
        result[profile]=dict(check(media,profile),archive=pin)
    return result


def lab():
    result={}
    for label,(directory,pin) in LAB.items():
        base=WORK/directory
        data=(base/'manifest.json').read_bytes()
        if sha256(data).hexdigest()!=pin:
            raise ValueError('manifest changed')
        files=json.loads(data)['files']
        root=evidence._local(base/'USB')
        seen=set()
        for entry in root.rglob('*'):
            directory=entry.is_dir()
            evidence._regular(entry,directory=directory)
            if directory:
                continue
            key=entry.relative_to(root).as_posix().lower()
            if key in seen or key not in files or files[key]['bytes']!=entry.stat().st_size:
                raise ValueError('unexpected package file or size')
            seen.add(key)
            digest=sha256()
            with entry.open('rb') as src:
                for chunk in iter(lambda:src.read(1024**2),b''):
                    digest.update(chunk)
            if digest.hexdigest()!=files[key]['sha256']:
                raise ValueError('package file mismatch')
        if seen!=set(files):
            raise ValueError('missing package file')
        result[label]=dict(files=len(seen),manifest=pin,installation='HOLD')
    return result


def budget(report):
    if report['status']=='STOP':
        return report
    disk=report['volumes']['DiskA']
    # Source: oasis53/SPACE.md. Only reject evidence, never approve a device.
    required=166745600-165078528
    available=min(disk.get('free',0),disk.get('available',0))
    if available < required:
        report['flags'].append('below_virtual_install_peak_delta')
    if disk.get('total')!=262144000 or disk.get('block')!=512:
        report['flags'].append('different_or_unknown_geometry')
    if not report['explorer_seen']:
        report['flags'].append('explorer_not_seen')
    if not report['stock']['match_119'] or report['stock']['extra_count']:
        report['flags'].append('app_inventory_review')
    # Also flag contradictions in otherwise complete-looking PC copies.
    if (report['os'].get('major'),report['os'].get('minor'))!=(6,0):
        report['flags'].append('unexpected_os')
    if (report['screen'].get('width'),report['screen'].get('height'))!=(800,480):
        report['flags'].append('screen_unconfirmed')
    if report['cpu'].get('arch')!=5:
        report['flags'].append('arm_unconfirmed')
    if any(not v.get('block') or 'available' not in v for v in report['volumes'].values()):
        report['flags'].append('volume_report_incomplete')
    if not report['memory'].get('physical') or not report['memory'].get('available'):
        report['flags'].append('ram_unconfirmed')
    if not report['driver_evidence']['usb_diskb_link']:
        report['flags'].append('usb_source_unconfirmed')
    report['space']=dict(available=available,virtual_delta=required,
                         virtual_return_delta=166450688-166250496,
                         headroom_vs_virtual_delta=available-required)
    report['assessment']='review_flags' if report['flags'] else 'manual_review_only'
    report['manual_checks']=['identity_061','independent_explorer','RBMedia_placement',
                             'power','storage_health','recovery_media','separate_approval']
    return report


def review_sw(folder,copy):
    source,duplicate=map(evidence._local,(folder,copy))
    if source.samefile(duplicate):
        raise ValueError('two separate copies required')
    def read(directory):
        name='sw_decode_bench.log'
        if {p.name for p in directory.iterdir()}!={name}:
            raise ValueError('only the SW log expected')
        return evidence._read(directory/name)
    data=read(source)
    if data!=read(duplicate) or data!=read(source):
        raise ValueError('copy mismatch')
    return dict(parse_sw(data),copy_checked=True)


def parse_sw(data):
    from gates46_results import parse
    try:
        result=parse(data)
    except (AssertionError, StopIteration, KeyError, IndexError, ArithmeticError) as exc:
        raise ValueError('incomplete or inconsistent SW result') from exc
    if result['header']['gops']!=1 or result['header']['mask']!=15:
        raise ValueError('expected the isolated short comparison')
    return dict(result,installation='HOLD')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    cmd=p.add_subparsers(dest='command',required=True)
    for name in ('stage','lab'):
        cmd.add_parser(name)
    test=cmd.add_parser('check')
    test.add_argument('profile',choices=KITS)
    test.add_argument('root',type=Path)
    for action in ('review','review-sw'):
        read=cmd.add_parser(action)
        read.add_argument('folder',type=Path)
        read.add_argument('copy',type=Path)
    args=p.parse_args()
    if args.command=='stage':
        report=stage()
    elif args.command=='lab':
        report=lab()
    elif args.command=='check':
        report=check(args.root,args.profile)
    elif args.command=='review-sw':
        report=review_sw(args.folder,args.copy)
    else:
        report=budget(evidence.inspect(args.folder,args.copy))
    print(json.dumps(report,indent=2))
    return 3 if report.get('status')=='STOP' else 2 if report.get('flags') else 0


if __name__=='__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, AssertionError, LookupError, ArithmeticError, TypeError):
        print(json.dumps(dict(status='invalid_or_incomplete',installation='HOLD')))
        sys.exit(1)
