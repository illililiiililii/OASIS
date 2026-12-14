"""Build the offline .061 PE loader diagnostic for an isolated emulator image."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zlib import crc32

import av
import pefile

from build_ce_minimal import import_assembly, native_sections, pe_image, ROOT
from inspect_ce_pe import inspect, rom_exports
from measure_ce_ffmpeg import ce, decoder, planar_bytes, reference

PIN = '7476ab8809fcab21445810b6f6aa33667c90f021594e04310ce77d694257b9e3'
FIXTURE = '2bb742952207486ba873f9b15bf781ef568e8d2835de84bb069664399c540b50'
API = ('OutputDebugStringW', 'IsProcessorFeaturePresent', 'LoadLibraryW', 'FreeLibrary',
       'GetProcAddressW', 'LocalAlloc', 'LocalFree', 'Sleep', 'ExitThread')
NAME = 'i30ff9.dll'


def header():
    frames = [au for au, _ in ce.stress_frames(30, 12, motion=True)]
    if sha256(b''.join(frames)).hexdigest() != FIXTURE:
        raise ValueError('Reproduce the pinned 800x480 Baseline input first')
    refs = reference(frames[:2])
    codec = decoder()
    i420, uyvy = [], []
    result = []
    for i, au in enumerate(frames[:2]):
        frame, = codec.decode(av.Packet(au))
        yuv = planar_bytes(frame)
        packed = bytearray(768000)
        for line in range(480):
            where = line * 1600
            off = 400 * (line//2)
            packed[where:where+1600:4] = yuv[384000+off:384400+off]
            packed[where+1:where+1600:2] = yuv[800*line:800*(line+1)]
            packed[where+2:where+1600:4] = yuv[480000+off:480400+off]
        if (sha256(yuv).hexdigest(), sha256(packed).hexdigest()) != refs[i]:
            raise ValueError('Reference output mismatch')
        i420.append(crc32(yuv))
        uyvy.append(crc32(packed))
        result.append(f'static const uint8_t au{i}[{len(au)+64}] __attribute__((aligned(64))) = ' +
                      '{' + ','.join(map(str, au)) + '};')
    table = [crc32(bytes([i]), 0xffffffff) ^ 0xffffffff for i in range(256)]
    for name, values in (('crc_table',table),('expected_i420',i420),('expected_uyvy',uyvy),
                         ('lengths',list(map(len,frames[:2])))):
        result.append(f'static const unsigned {name}[] = ' +
                      '{' + ','.join(f'0x{v:08x}U' for v in values) + '};')
    result.append('static const uint8_t *const inputs[] = {au0,au1};')
    return '\n'.join(result)+'\n'


def build(compiler, rom, strict, out):
    if out.name not in ('probe','probe2','probe3') or out.exists() or not __debug__:
        raise ValueError('Choose a fresh isolated probe directory and enable assertions')
    data = bytearray(strict.read_bytes())
    scalar = out.name == 'probe3'
    library = 'i30sf9.dll' if scalar else NAME
    if sha256(data).hexdigest() != ('29ab9bb4ff3055d2d43d8b0d011479ac0a9e4bd72e70dd2097c1eceed1b699b8' if scalar else PIN):
        raise ValueError('Unverified PE. Rebuild the strict H.264 trial first')
    # The only change to the existing linked DLL is its export directory name.
    pe = pefile.PE(data=bytes(data))
    off = pe.get_offset_from_rva(pe.DIRECTORY_ENTRY_EXPORT.struct.Name)
    label = b'soft.bench\0' if scalar else b'decoder.bench\0'
    assert data[off:off+len(label)] == label
    data[off:off+len(label)] = library.encode('ascii').ljust(len(label), b'\0')
    # Entry consists of ARM scalar code only. With a null arena, detach
    # takes the branch at 0x1018 and does not invoke even LocalFree.
    import capstone
    cs = capstone.Cs(capstone.CS_ARCH_ARM,capstone.CS_MODE_ARM)
    assert pe.OPTIONAL_HEADER.AddressOfEntryPoint == 0x1000
    assert [i.mnemonic for i in cs.disasm(pe.get_data(0x1000,44),0x1000)] == [
        'push','subs','bne','ldr','ldr','cmp','beq','bl','str','mov','pop']
    if not scalar:
        # D16+ are outside the observed .061 VFP owner-switch save set.
        for rva, op, regs in ((0x14e8,'vld1.8','{d20, d21}'),(0x1514,'vzip.8','d16, d17')):
            ins, = cs.disasm(pe.get_data(rva,4),rva)
            assert ins.mnemonic == op and regs in ins.op_str
    exports = rom_exports(rom)
    with TemporaryDirectory(dir=out.parent) as scratch:
        work = Path(scratch)
        (work/'ff9_fixture.h').write_text(header(),encoding='ascii')
        (work/'api.S').write_text(import_assembly(exports,API),encoding='ascii')
        elf = work/'probe.elf'
        variant = ['-DFF9_LOAD_FIRST'] if out.name == 'probe2' else ['-DFF9_SCALAR'] if scalar else []
        subprocess.run([compiler,*variant,'-march=armv4t','-marm','-Os','-ffreestanding','-fshort-wchar',
                        '-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-stack-protector',
                        '-Wall','-Wextra','-Werror','-nostdlib','-static','-I.',
                        f'-Wl,-T,{ROOT/"src/ce/ce_minimal.ld"}',ROOT/'tests/ce_ffmpeg_loader9.c',
                        'api.S','-lgcc','-o',elf],cwd=work,check=True)
        exe = pe_image(*native_sections(elf),api=API)
        for name, content, wanted in (('i30aa.exe',exe,API),(library,data,('LocalAlloc','LocalFree'))):
            target = work/name
            target.write_bytes(content)
            report = inspect(target,exports)
            if [row['name'] for row in report['imports']] != list(wanted):
                raise ValueError('Unexpected imports')
            print(json.dumps(dict(name=name,size=len(content),sha256=sha256(content).hexdigest(),imports=wanted)))
        out.mkdir()
        for name in ('i30aa.exe',library):
            with (out/name).open('xb') as f:
                f.write((work/name).read_bytes())


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('compiler','rom','strict','out'):
        p.add_argument(arg,type=Path)
    build(**vars(p.parse_args()))
