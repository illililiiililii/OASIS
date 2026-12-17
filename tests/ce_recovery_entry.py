"""Check .061 ROM startup metadata and run its launcher with an in-memory filesystem."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from struct import unpack_from
import sys

from fs.memoryfs import MemoryFS

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from gd13my_recovery_preflight import ROM_SHA256
from phase1_rom import expand, inspect_rom
from verify_gd13my_oem_recovery import APP, launch, startup_image


def hive_value(data, offset, key):
    # Structure verified only for the exact pinned .061 default.hv value records.
    kind, length, chars = unpack_from('<HHH', data, offset - 6)
    end = offset + 2 * chars
    if data[offset:end].decode('utf-16-le') != key:
        raise ValueError(key)
    value = data[end:end + length]
    if kind == 1 and value.endswith(b'\0\0'):
        return value[:-2].decode('utf-16-le')
    if kind == 3 and length == 2:
        return int.from_bytes(value, 'little')
    raise ValueError((offset, key, kind, length))


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('rom', type=Path)
    path = args.parse_args().rom
    image = path.read_bytes()
    if sha256(image).hexdigest() != ROM_SHA256:
        raise ValueError('Expected the .061 ROM')
    toc, read = inspect_rom(image, include_reader=True)

    def get(name):
        entry, = [r for r in toc['contents'] if r['name'] == name and r['kind'] == 'file']
        data = read(entry['stored_va'], entry['packed'])[0]
        return data if entry['packed'] == entry['unpacked'] else expand(data, entry['unpacked'])

    hive = get('default.hv')
    values = {}
    for offset, key, expected in (
        (0x30e36, 'Launch25', 'AVNSysInit.exe'),
        (0x30e7e, 'Depend100', 30),
        (0x30eaa, 'Launch100', 'AutoStartUp.exe'),
        (0x30f22, 'Launch50', ''),
        (0x30f7a, 'Launch60', 'servicesStart.exe'),
        (0x21f3a, 'StartUp', r'\Windows\StartUp'),
        (0x21ca2, 'UploadClient', r'\DISKA3\Dw.exe'),
    ):
        values[key] = hive_value(hive, offset, key)
        if values[key] != expected:
            raise ValueError((key, values[key]))
    init = [line.strip() for line in get('initobj.dat').decode('utf-16-le').splitlines()
            if not line.lstrip().startswith(';') and re.search('startup', line, re.I)]
    if init != [r'Directory("\Windows"):-Directory("StartUp")']:
        raise ValueError(init)
    if get('startup.ini').splitlines() != [b'[.ShellClassInfo]', br'LocalizedResourceName=@\Windows\ceshell.dll,-20490']:
        raise ValueError('Check startup.ini')
    startup = startup_image(path)
    outcomes = {}
    for case, loader, forced, root_recovery, expected in (
        ('missing', None, False, False, [r'\Windows\explorer.exe']),
        ('bad-loader', b'', False, False, [r'\Windows\explorer.exe']),
        ('loader-started', b'MZ', False, False, []),
        ('unchanged-root-attached', b'MZ', False, True, []),
        ('forced-no-root', None, True, False, [r'\Windows\explorer.exe']),
        ('forced-root-attached', None, True, True, [r'\Temp\AVNRecovery.exe']),
    ):
        with MemoryFS() as fs:
            if loader is not None:
                fs.makedir('/Application')
                fs.writebytes(APP, loader)
            events = launch(startup, fs, forced=forced, removable=root_recovery)
        paths = [e[1] for e in events if e[0] == 'shell_execute']
        if paths != expected:
            raise ValueError((case, events))
        outcomes[case] = events
    explorer = r'\Windows\explorer.exe'
    temporary = r'\Temp\AVNRecovery.exe'
    for case, loader, options, expected in (
        ('missing-calibration-with-loader', True, dict(calibration_ready=False),
         [('shell_execute', 'Touch_Calib.EXE'), ('create_process', APP.casefold())]),
        ('calibrator-failure-with-loader', True,
         dict(calibration_ready=False, shell_errors=('Touch_Calib.EXE',)),
         [('shell_execute', 'Touch_Calib.EXE'), ('shell_execute', explorer), ('create_process', APP.casefold())]),
        ('calibrator-failure-without-loader', False,
         dict(calibration_ready=False, shell_errors=('Touch_Calib.EXE',)),
         [('shell_execute', 'Touch_Calib.EXE'), ('shell_execute', explorer),
          ('create_process', APP.casefold()), ('shell_execute', explorer)]),
        ('forced-internal-root-before-loader', True, dict(forced=True, internal_recovery=True),
         [('copy_recovery', r'\DiskB\AVNRecovery.exe'), ('copy_recovery', r'\DiskA\AVNRecovery.exe'),
          ('shell_execute', temporary)]),
        ('forced-invalid-temp-does-not-start-app', True,
         dict(forced=True, removable=True, shell_errors=(temporary,)),
         [('copy_recovery', r'\DiskB\AVNRecovery.exe'), ('shell_execute', temporary), ('shell_execute', explorer)]),
    ):
        with MemoryFS() as fs:
            if loader:
                fs.makedir('/Application')
                fs.writebytes(APP, b'MZ')
            events = launch(startup, fs, **options)
        actions = [(kind, path.casefold() if kind == 'create_process' else path)
                   for kind, path, *_ in events
                   if kind in ('shell_execute', 'create_process', 'copy_recovery')]
        if actions != expected:
            raise ValueError((case, events))
        outcomes[case] = events
    print(json.dumps(dict(values=values, init=init, arm_api_doubles=outcomes), indent=2))


if __name__ == '__main__':
    main()
