"""Build a separate .061 CE ARM stock/space input check. Does not stage media."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from build_ce_minimal import import_assembly, native_sections, pe_image
from inspect_ce_pe import ROOT, inspect, rom_exports
from av10_keep import load, OFFICIAL, OEM
from audit_gd13my_oem_app import app_files
from oasis30_cycle import ROOT as HOLD, PINS, lab

API=('CreateFileW','GetFileSize','GetFileAttributesW','GetLastError','ReadFile',
     'CloseHandle','GetDiskFreeSpaceExW','GetProcessHeap','HeapAlloc','HeapFree',
     'OutputDebugStringW','ExitThread')


def members(root=HOLD, pins=PINS):
    pair=load(OEM/'GD13MY')
    candidate=load(root/'USB/GD13MY')
    for blobs,expected in ((pair,OFFICIAL),(candidate,pins)):
        if tuple(sha256(b).hexdigest() for b in blobs)!=expected:
            raise ValueError('Untrusted archive')
    files=list(app_files(*pair))
    updates=list(app_files(*candidate))
    if any(len(rows)!=count or len({name.casefold() for name,_ in rows})!=count
           for rows,count in ((files,119),(updates,122))):
        raise ValueError('Wrong member count')
    # Conservative data-only screen, keep all existing members charged.
    minimum=512*(1+sum((len(data)+511)//512 for _,data in updates))
    return files,max(minimum,32<<20)


def header(files,minimum):
    rows=[]
    for name,data in files:
        path=name.lower().replace('/',chr(92))
        if not path.startswith(chr(92)) or len(path)>230 or not path.isascii() or '..' in path:
            raise ValueError(name)
        encoded=json.dumps(chr(92)+'DiskA'+path)
        values=','.join(map(str,sha256(data).digest()))
        rows.append(f'    {{L{encoded},{len(data)},{{{values}}}}},')
    return '\n'.join([f'#define MIN_DISKA {minimum}U','static const Member stock[]={',*rows,'};',''])


def build(folder):
    files,minimum=members()
    b=lab.WORK/'work/renew-26-rear-nav-check/dependencies/bearssl-0.6'
    ce=ROOT/'src/ce'
    sources=[ce/'experiments/ce_stock30.c',b/'src/hash/sha2small.c',
             b/'src/codec/dec32be.c', b/'src/codec/enc32be.c']
    exports=rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS']))
    folder.mkdir(exist_ok=False)
    with TemporaryDirectory() as d:
        tmp=Path(d)
        asm,elf=tmp/'api.S',tmp/'check.elf'
        asm.write_text(import_assembly(exports,API),encoding='ascii')
        (tmp/'stock30.h').write_text(header(files,minimum),encoding='ascii')
        subprocess.run([os.environ['GD13MY_HOME_CC'],'-march=armv4t','-marm','-O2',
            '-ffreestanding','-fshort-wchar','-ffunction-sections','-fdata-sections',
            '-nostdlib','-static',f'-Wl,--gc-sections,-T,{ce/"ce_minimal.ld"}',
            *['-I'+str(p) for p in (tmp,ce,b/'inc',b/'src')],*sources,asm,'-lc','-lgcc',
            '-o',elf],cwd=tmp,check=True)
        exe=folder/'stock30.exe'
        exe.write_bytes(pe_image(*native_sections(elf),api=API))
        report=inspect(exe,exports)
        if tuple(i['name'] for i in report['imports'])!=API:
            raise ValueError('Unexpected API')
        report.update(sha256=lab.file_hash(exe), stock_files=len(files), min_free=minimum,
                      source=OFFICIAL, budget_only=PINS, installation='HOLD')
        (folder/'abi.json').write_text(json.dumps(report,indent=2))
        print(report['sha256'],minimum)


if __name__=='__main__':
    build(lab.WORK/'astra30'/Path(sys.argv[1]).name)
