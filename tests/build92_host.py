"""Build an ephemeral, emulator-only planar video device. No change to any package."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import os
import subprocess
from tempfile import TemporaryDirectory

from elftools.elf.elffile import ELFFile
from build_ce_minimal import ROOT, import_assembly, native_sections, pe_image
from build_ce_usb import dll_sections
from build_ce_ffmpeg_pe import NAMES
from inspect_ce_pe import rom_exports

API = ('LocalAlloc','LocalFree','GetSystemTimeAsFileTime')


@dataclass(frozen=True)
class Fixture:
    data: bytes
    anchor: int
    service: int
    mailbox: int
    color: int = 0


def build(*, color=False, packed=False):
    if (packed and not color) or not __debug__ or Path.cwd() != ROOT:
        raise ValueError('checked PC repository required')
    compiler = Path(os.environ['GD13MY_HOME_CC']).resolve(strict=True)
    exports = rom_exports(Path(os.environ['GD13MY_HOME_EXPORTS']))
    with TemporaryDirectory(dir=ROOT.parent/'Temp') as tmp:
        folder = Path(tmp)
        ld = folder/'fixture.ld'
        asm = folder/'imports.S'
        elf = folder/'guest.elf'
        asm.write_text(import_assembly(exports, API),encoding='ascii')
        script = (ROOT/'src/ce/ce_minimal.ld').read_text()
        ld.write_text(script.replace('*(.data .data.*)', '*(.data .data.*) *(.bss .bss.* COMMON)'))
        subprocess.run([compiler,'-DOASIS_PC_HOST92',*(['-DOASIS_PC_COLOR92'] if color else []),
                        *(['-DOASIS_PC_UY92'] if packed else []),'-marm','-march=armv5te','-mword-relocations',
                        '-O2','-ffreestanding','-Wall','-Wextra','-Werror','-nostdlib','-static',
                        '-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-stack-protector',
                        f'-Wl,--emit-relocs,-T,{ld}', ROOT/'tests/ce_host92.c', asm, '-o', elf],
                       cwd=folder, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        sections, entry, directory, iat = native_sections(elf)
        data = pe_image(dll_sections(elf,sections,'i30sf9.dll',NAMES),entry,directory,iat,API,dll=True)
        with elf.open('rb') as stream:
            image = ELFFile(stream)
            symbols = image.get_section_by_name('.symtab')
            def address(name):
                symbol, = symbols.get_symbol_by_name(name)
                return symbol['st_value'] - 0x10000
            rel = image.get_section_by_name('.rel.text')
            link, = [r['r_offset'] - 0x10000 + 4 for r in rel.iter_relocations()
                     if symbols.get_symbol(r['r_info_sym']).name == 'GetSystemTimeAsFileTime'
                     and r['r_info_type'] == 28]
            return Fixture(bytes(data), link, address('service92'), address('mailbox'),
                           address('color_job') if color else 0)


if __name__ == '__main__':
    result = build()
    print(len(result.data), sha256(result.data).hexdigest(),result.anchor,result.service,result.mailbox)
