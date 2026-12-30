"""Build only the PC DirectDraw consumer. No receiver, phone or release files."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from elftools.elf.elffile import ELFFile
from build_ce_minimal import ROOT, import_assembly, native_sections, pe_image
from build_ce_usb import CODEGEN_FLAGS, NAVIGATION_MODULE, NATIVE_API, dll_sections
from inspect_ce_pe import rom_exports

ORIGINAL='771c9d6724dcf84c20b1ef59f967edbe54ddcd560192a368bffe78314f639d04'
ROWS='f26008d6ffb6ead607dc20bdb9715f9e7d6f493fc7942f9c9f50804b24c7701d'
API=(*NATIVE_API,'LoadLibraryW','GetProcAddressW','FreeLibrary','GetClipBox','IsProcessorFeaturePresent')
EXPORTS=('I30AutoStartProjection','I30RouteProjectionTouch','I30StockDisplayChanged','I30ToggleProjection')
NATIVE=('OASIS_ROUTE62','OASIS_TRANSITION83','OASIS_GRACE19','OASIS_OWNER54','OASIS_CLAIM56',
        'OASIS_EXIT55','OASIS_RECHECK55','OASIS_CONTACT_RELEASE',
        'I30_CE_DDRAW_OUTPUT','I30_CE_DSP_VIDEO','I30_CE_NEON_UYVY')


PRESENT109='95131b8c12691a69d98aeb0118da0861c8675d522b304f2f09331e582295f9d0'


def compile_nav(trial,*,present109=False):
    if not __debug__ or Path.cwd()!=ROOT or NAVIGATION_MODULE!='i30nav.dll':
        raise ValueError('local PC build only')
    src=ROOT/'src/ce'
    cc=Path(os.environ['GD13MY_HOME_CC']).resolve(strict=True)
    opts=(*CODEGEN_FLAGS['armv4t-os'][0],'-Wall','-Wextra','-Werror','-ffreestanding','-fshort-wchar',
          '-fno-stack-protector','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-nostdlib','-static')
    with TemporaryDirectory(dir=ROOT.parent/'Temp') as name:
        work=Path(name)
        def invoke(*args):
            subprocess.run([cc,*opts,*args],cwd=work,check=True,timeout=45,
                           env=dict(os.environ,TEMP=name,TMP=name,TMPDIR=name),
                           creationflags=subprocess.CREATE_NO_WINDOW)
        asm=work/'imports.S'
        asm.write_text(import_assembly(rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS'])),API),encoding='ascii')
        cpp=work/'ce_aa_native_display.cpp'
        source=(src/cpp.name).read_text(encoding='utf8')
        match='state->ddraw_neon = IsProcessorFeaturePresent(I30_PF_ARM_NEON) != 0;'
        assert source.count(match)==1
        source=source.replace(match,'state->ddraw_neon = false;')
        if present109:
            assert not trial
            source='#define OASIS_PRESENT109 1\n'+source
        if trial:
            loop='    for (unsigned y = 0; y < geometry->height; ++y)\n        __builtin_memcpy(surface + y * stride, source + y * row, row);'
            assert source.count(loop)==1
            source=source.replace(loop,'#include "rows92.inc"\n'+loop)
        cpp.write_text(source,encoding='utf8')
        invoke('-march=armv7-a','-mtune=cortex-a8','-mfpu=neon','-mfloat-abi=softfp','-fno-lto','-O3',
               '-c',src/'ce_aa_uyvy_neon.c','-o','uyvy-neon.o')
        invoke(*(f'-D{k}=1' for k in NATIVE),'-DOASIS_PC_ROWS92=1',f'-I{src}',f'-I{ROOT}/tests',
               '-fno-exceptions','-fno-rtti','-c',cpp,'-o','navigation.o')
        elf=work/'i30nav.dll.elf'
        invoke(f'-Wl,--emit-relocs,-T,{src/"ce_minimal.ld"}','-o',elf,asm,'-DI30_VID1_STREAM23',
               src/'ce_aa_usb_session.c','uyvy-neon.o','navigation.o','-lc','-lgcc')
        sections,entry,directory,iat=native_sections(elf)
        data=bytes(pe_image(dll_sections(elf,sections,NAVIGATION_MODULE,EXPORTS),entry,directory,iat,API,dll=True))
        with elf.open('rb') as stream:
            symbols=ELFFile(stream).get_section_by_name('.symtab')
            rva,=[s['st_value']-0x10000 for s in symbols.iter_symbols()
                  if 'copy_packed_uyvy' in s.name and s['st_info']['type']=='STT_FUNC']
        expected=PRESENT109 if present109 else ROWS if trial else ORIGINAL
        if sha256(data).hexdigest()!=expected or rva!=(10564 if present109 else 10876) or len(data)!=33280:
            raise ValueError('unexpected PC surface consumer')
        return data,rva


if __name__=='__main__':
    for trial in (False,True):
        data,entry=compile_nav(trial)
        print(trial,len(data),entry,sha256(data).hexdigest(),flush=True)

def install(image,parts,sectors,*,present109=False):
    """Replace just this PC-owned file in a fresh, volatile emulator overlay."""
    from check89_live import mount, PREF, config
    from oasis88_package import DYNAMIC, SW
    if not __debug__ or DYNAMIC[SW/NAVIGATION_MODULE]!=ORIGINAL:
        raise ValueError('original PC navigation component required')
    path='/Application/NAVI/'+NAVIGATION_MODULE
    old,_=compile_nav(False)
    new,_=compile_nav(not present109,present109=present109)
    assert sha256(old).hexdigest()==ORIGINAL and sha256(new).hexdigest()==(PRESENT109 if present109 else ROWS)
    assert len(old)==len(new)==33280 and sha256(config(image,parts,sectors)).hexdigest()==PREF
    with mount(image,parts,sectors,0,True) as fs:
        assert fs.readbytes(path)==old
        with fs.openbin(path,'r+') as stream:
            assert stream.write(new)==len(old)
    with mount(image,parts,sectors,0) as fs:
        assert fs.readbytes(path)==new
    assert sha256(config(image,parts,sectors)).hexdigest()==PREF
