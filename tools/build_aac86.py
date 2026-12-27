"""Offline .061 AAC-LC throughput diagnostic. No external codec load or playback."""
from hashlib import sha256
from pathlib import Path
import json
import os
import sys
from zlib import crc32
from shutil import copyfile

from build_gates43 import BASE, WORK, CE, FF, rom_exports, import_assembly, inspect
from gates44_media import expected, validate_pins

TOOL='aac_decode_bench'
API=BASE+'GetFileAttributesW GetLastError VirtualAlloc VirtualFree GlobalMemoryStatus QueryPerformanceCounter QueryPerformanceFrequency'.split()
REF='05aeb401263fac2bb639cd1502ceccf2bcc1b2fc199de7b12d9c18396f0365c9'


def vectors():
    from check84_audio import signal, wrap, Library
    ref=WORK/'astra84/sat84/i30lc50.dll'
    if sha256(ref.read_bytes()).hexdigest()!=REF:
        raise ValueError('reference drift')
    lib=Library(ref)
    header=['static const unsigned char vector86[] = {']
    lengths=[]
    offsets=[]
    crcs=[]
    assert lib.start(b'\x11\x90')==0
    packets=[]
    for p in signal(256000,95):
        data=wrap(bytes(p))
        pcm=lib.decode(data,True)
        assert 7<len(data)<=1543 and len(pcm)==4096
        offsets.append(sum(lengths))
        packets.append(data)
        lengths.append(len(data))
        crcs.append(crc32(pcm))
        header.append(','.join(map(str,data))+',')
    assert lib.stop()==0 and len(crcs)==96 and len(set(crcs))>60
    lib.detach()
    header+=['};','#define COUNT86 '+str(len(crcs))]
    for key,values in [('offsets86',offsets),('sizes86',lengths),('crc86',crcs)]:
        header+=['static const unsigned '+key+'[]={'+','.join(map(str,values))+'};']
    return '\n'.join(header)+'\n',sha256(b''.join(packets)).hexdigest()


def link_bench(tmp,args,header):
    exports=rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS']))
    (tmp/'api.S').write_text(import_assembly(exports,API))
    script=(CE/'ce_minimal.ld').read_text()
    (tmp/'gate.ld').write_text(script.replace('*(.data .data.*)', 'BYTE(0) *(.data .data.*) *(.bss .bss.* COMMON)'))
    (tmp/'vectors86.h').write_text(header)
    # Isolate the scalar heap's detach symbol from the EXE entry point.
    src=str(CE.parents[1]/'tests/oasis50_fixed.c')
    (tmp/'scalar86.c').write_text('#define i30_ce_entry release86\n#include "oasis50_fixed.c"\n')
    args[args.index(src)]='scalar86.c'
    args+=['-I'+str(CE),'-I'+str(CE.parents[1]/'tests'),'-DI30_AAC50_DLL',
           '-fno-short-wchar','-DSW46_UTF16','-DGATE47','-DTOOL="'+TOOL+'"',
           '-Wl,--gc-sections,-T,gate.ld','api.S',str(CE/'gates/gate.c'),str(CE/'gates/aac_decode_bench.c')]
    return tmp/'bench.elf',API


def main(tag):
    if not __debug__ or not tag.isascii() or not tag.isalnum():
        raise ValueError('fresh tag')
    from build_oasis50_fixed import build
    out=WORK/'astra86'/tag
    out.mkdir()
    root=out/'USB'/'OASIS43'
    root.mkdir(parents=True)
    header,digest=vectors()
    exe=root/(TOOL+'.exe')
    build(FF,exe,bench86=header,pack79=True)
    report=inspect(exe,rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS'])))
    assert [s['name'] for s in report['imports']]==API
    exe.with_suffix('.log').write_bytes(('OASIS43 '+TOOL+' NEW\r\n').encode())
    copyfile(WORK/'astra77/Field77/SW/USB/OASIS43/FFmpeg-LGPL.txt',root/'FFmpeg-LGPL.txt')
    pins={'oasis43/'+p.name.lower():sha256(p.read_bytes()).hexdigest() for p in root.iterdir()}
    assert pins['oasis43/ffmpeg-lgpl.txt']==expected('sw')['oasis43/ffmpeg-lgpl.txt']
    validate_pins(root.parent,pins)
    record=dict(fixture=digest,files=pins,exe_bytes=exe.stat().st_size,imports=API)
    (out/'abi.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record))


if __name__=='__main__':
    main(sys.argv[1])
