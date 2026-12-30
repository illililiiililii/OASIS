"""Check the reviewed A010 SW codec interfaces in memory. No release decision."""
from hashlib import sha256

import pefile

from oasis88_package import DYNAMIC

SYMBOLS={
    'i30lc50.dll': ('start50','step50','stop50','used50'),
    'i30sf9.dll': ('decoder_open','decoder_step','decoder_close'),
}


def interface(blob, required):
    try:
        with pefile.PE(data=blob,fast_load=True) as pe:
            pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
            if (pe.FILE_HEADER.Machine!=450 or pe.OPTIONAL_HEADER.Subsystem!=9 or
                    not pe.FILE_HEADER.Characteristics & 0x2000):
                raise ValueError('expected ARM CE DLL')
            exports=getattr(pe,'DIRECTORY_ENTRY_EXPORT',None)
            present={s.name for s in exports.symbols if s.name and not s.forwarder and s.address} if exports else set()
            if not all(name.encode('ascii') in present for name in required):
                raise ValueError('missing SW export')
            # Only consider resident, readable image data. A string in
            # trailing file padding cannot be passed to the WinCE loader.
            return [s.get_data()[:s.Misc_VirtualSize] for s in pe.sections
                    if s.Characteristics & 0x40000000 and not s.Characteristics & 0x02000000]
    except pefile.PEFormatError as e:
        raise ValueError('invalid ARM CE module') from e


def review_sw(driver, providers):
    """Require both existing decoder providers, even for a smaller driver."""
    pins={path.name:pin for path,pin in DYNAMIC.items() if path.name in SYMBOLS}
    if pins.keys()!=SYMBOLS.keys() or providers.keys()!=SYMBOLS.keys():
        raise ValueError('incomplete or mixed decoder set')
    segments=interface(driver,('USBDeviceAttach',))
    missing=[]
    for dll,names in SYMBOLS.items():
        data=providers[dll]
        if sha256(data).hexdigest()!=pins[dll]:
            raise ValueError('unexpected decoder build')
        interface(data,names)
        for item in ('\\DiskA\\Application\\NAVI\\'+dll,*names):
            if not any((item+'\0').encode('utf-16le') in segment for segment in segments):
                missing.append(item)
    return dict(matched=not missing,missing=missing,providers=len(providers),
                required=sum(len(names)+1 for names in SYMBOLS.values()))


def require_sw(driver, providers):
    report=review_sw(driver,providers)
    if not report['matched']:
        raise ValueError('incomplete SW decoder references',report['missing'])
    return report
