"""Read-only checks for the R14 enhanced payload. No workstation credential fallback."""
import json
import os
from pathlib import Path
from hashlib import sha256

import pefile

from oasis91_runtime import interface, SYMBOLS

ROM_PIN = '061fc6f8451141395ffcfed0e110f238f62215d1ccb5f29a58ea83fbb1fac9c9'
COUNTS = {'i30aa.exe':46, 'i30nav.dll':62, 'i30usb.dll':54, 'i30ddraw.dll':12,
          'i30sf9.dll':2, 'i30lc50.dll':2}
NAVI = '/application/navi/'


def imports(image, modules):
    with pefile.PE(data=image, fast_load=True) as pe:
        if pe.FILE_HEADER.Machine != 0x1c2 or pe.OPTIONAL_HEADER.Subsystem != 9:
            raise ValueError('ARM CE required')
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
        total = 0
        for entry in pe.DIRECTORY_ENTRY_IMPORT:
            dll = entry.dll.decode('ascii').lower()
            if dll not in ('coredll.dll','ddraw.dll') or dll not in modules:
                raise ValueError('unverified dependency')
            exports = modules[dll]['exports']
            for imp in entry.imports:
                if imp.name is not None:
                    matches = [r for r in exports if r['name'] == imp.name.decode('ascii')]
                else:
                    matches = [r for r in exports if r['ordinal'] == imp.ordinal]
                if len(matches) != 1:
                    raise ValueError('ambiguous or missing ROM export')
                total += 1
        return total


def runtime_contract(files, expected):
    """Only evidence from the pinned APP and .061 export inventory counts."""
    raw = Path(os.environ['GD13MY_HOME_EXPORTS']).read_bytes()
    if sha256(raw).hexdigest() != ROM_PIN:
        raise ValueError('unrecognized ROM evidence')
    modules = json.loads(raw)['modules']
    result = {}
    for name, count in COUNTS.items():
        key = NAVI+name
        if key not in files or sha256(files[key]).hexdigest()!=expected[key]:
            raise ValueError('unverified module '+name)
        result[name] = imports(files[key], modules)
        if result[name] != count:
            raise ValueError('unexpected imports for '+name)
    receiver = interface(files[NAVI+'i30usb.dll'], ('USBDeviceAttach',))
    def required(s):
        if not any((s+'\0').encode('utf-16le') in b for b in receiver):
            raise ValueError('missing reference '+s)
    for name, symbols in SYMBOLS.items():
        interface(files[NAVI+name], symbols)
        required('\\DiskA\\Application\\NAVI\\'+name)
        for s in symbols:
            required(s)
    required('\\DiskA\\Application\\NAVI\\i30ddraw.dll')
    for suffix in ('', '-key'):
        for fmt in ('.der','.pem'):
            required('\\DiskA\\Application\\NAVI\\i30-aare-client'+suffix+fmt)
    if any('i30-aare-client' in s.casefold() for s in set(files)|set(expected)):
        raise ValueError('unexpected identity in reusable PC kit')
    return dict(rom=ROM_PIN, imports=result, checked=sum(result.values()),
                sw_providers=sorted(SYMBOLS), identity_in_payload=False,
                field_eligible=False, physical_test=False)
