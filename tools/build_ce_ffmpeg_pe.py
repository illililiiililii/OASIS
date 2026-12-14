"""Relocatable ARM PE experiment for Unicorn. Requires -mword-relocations throughout."""
import argparse
import json
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from build_ce_usb import ROOT, dll_sections
from build_ce_minimal import import_assembly, native_sections, pe_image

API = ('LocalAlloc','LocalFree')
NAMES = ('decoder_open','decoder_step','decoder_pack','heap_used','decoder_close')

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for k in ('compiler','rom','ffmpeg','out'):
        p.add_argument(k,type=Path)
    a = p.parse_args()
    if a.out.exists() or a.out.name != 'decoder.bench':
        p.error('Choose a new decoder.bench path')
    exports = {e['name']:e['ordinal'] for e in json.loads(a.rom.read_bytes())['modules']['coredll.dll']['exports']}
    with TemporaryDirectory() as root:
        elf, imp, ld = [Path(root)/s for s in ('f.elf','imp.S','f.ld')]
        imp.write_text(import_assembly(exports,API))
        # Include zero-filled state inside the relocated writable section.
        script = (ROOT/'src/ce/ce_minimal.ld').read_text()
        ld.write_text(script.replace('*(.data .data.*)', '*(.data .data.*) *(.bss .bss.* COMMON)'))
        install = a.compiler.resolve().parent.parent
        libs = [*install.glob('lib/gcc/arm-none-eabi/*/arm/v5te'),install/'arm-none-eabi/lib/arm/v5te']
        libs = [path/'softfp' for path in libs]
        if len(libs) != 2 or not all(d.is_dir() for d in libs):
            raise ValueError('ARM-state newlib required')
        subprocess.run([a.compiler,*(f'-L{d}' for d in libs),'-mcpu=cortex-a8','-marm','-mword-relocations','-mfpu=neon',
                        '-mfloat-abi=softfp','-fno-short-enums','-O3','-DI30_CE_PE_BENCH',
                        '-ffunction-sections','-fdata-sections','-I.','-nostdlib',
                        f'-Wl,--emit-relocs,--gc-sections,-T,{ld}'+''.join(',-u,'+n for n in NAMES),
                        ROOT/'tests/ffmpeg_arm_probe.c',imp,'libavcodec/aom_film_grain.c',
                        'libavcodec/libavcodec.a','libavutil/libavutil.a','-Wl,--start-group',
                        libs[1]/'libm.a',libs[1]/'libc.a',libs[0]/'libgcc.a',libs[1]/'libnosys.a',
                        '-Wl,--end-group','-o',elf],
                       cwd=a.ffmpeg,check=True)
        sections,entry,directory,iat = native_sections(elf)
        sections = dll_sections(elf,sections,'decoder.bench',NAMES)
        data = pe_image(sections,entry,directory,iat,API,dll=True)
        import pefile
        from elftools.elf.elffile import ELFFile
        with elf.open('rb') as stream:
            # Do not let the generic builder silently ignore Thumb MOV32 pairs.
            for section in ELFFile(stream).iter_sections():
                if section['sh_type'] == 'SHT_REL':
                    for reloc in section.iter_relocations():
                        if reloc['r_info_type'] in (43,44,47,48):
                            raise ValueError('Rebuild all code with relocatable literals')
        pe = pefile.PE(data=data)
        if {e.type for b in pe.DIRECTORY_ENTRY_BASERELOC for e in b.entries} != {0,3}:
            raise ValueError('Expected only padding and HIGHLOW fixups')
        with a.out.open('xb') as file:
            file.write(data)
        print(sha256(data).hexdigest(),len(data))
