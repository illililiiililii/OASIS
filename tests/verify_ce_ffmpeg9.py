"""Run the ELF-free CE EXE/DLL pair with ROM-based COREDLL test doubles only."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import pefile
from unicorn.arm_const import (UC_ARM_REG_C1_C0_2, UC_ARM_REG_FPEXC, UC_ARM_REG_PC)
from emulate_ce_usb import Machine, MARK
from inspect_ce_pe import rom_exports

EXE2 = '1a5f2c63be110a3533b1b969170c64900a24135de7567ff46f8170967b035d8d'
EXE = 'cf7b80e4762b43d4ab51800aa37e0803b3de8bbb2832c58328d19f681e6c01ae'
DLL = '6995a7877dd1af70b661ca27ebaebe9734ca9593e43c51e03eee2f9642dbdfce'


SCALAR = '51b1f57e25f8f07e8354124a8cb59a25ec090ff82164925a59431279fccd2bae'
SOFT_DLL = '7195abcaf2ba82e7b1680b2d8632a4a02cdf8b1d67ad112231633bc3ae2fade0'


class Program(Machine):
    timeout_us = 90_000_000
    instruction_limit = 300_000_000

    def __init__(self, exe, dll, rom, address, case):
        super().__init__(exe, rom_evidence=rom)
        self.case = case
        self.scalar = sha256(exe.read_bytes()).hexdigest() == SCALAR
        self.load_first = sha256(exe.read_bytes()).hexdigest() == EXE2
        if case == 'damaged':
            # Change only the private Unicorn copy of the first raw test AU.
            from measure_ce_ffmpeg import ce
            au = next(iter(ce.stress_frames(30,12,motion=True)))[0]
            image = self.pe.get_memory_mapped_image()
            assert len(au)==22009 and image.count(au)==1
            start = len(au)//2
            self.cpu.mem_write(self.base+image.index(au)+start,bytes(len(au)-start))
        self.address = address
        self.allocations = {}
        self.trace = []
        self.exit = None
        self.loaded = False
        self.peak = 0
        pe = pefile.PE(data=dll)
        self.entry = address + pe.OPTIONAL_HEADER.AddressOfEntryPoint - self.base
        image = pe.get_memory_mapped_image(ImageBase=address)
        self.cpu.mem_map(address, pe.OPTIONAL_HEADER.SizeOfImage)
        self.cpu.mem_write(address, image)
        names = {v:k for k,v in rom_exports(rom).items()}
        for entry in pe.DIRECTORY_ENTRY_IMPORT[0].imports:
            self.put(address+entry.address-pe.OPTIONAL_HEADER.ImageBase, self.hook(names[entry.ordinal]))
        self.exports = {s.name.decode():address+s.address for s in pe.DIRECTORY_ENTRY_EXPORT.symbols}
        if self.scalar or case == 'no-neon':
            self.cpu.reg_write(UC_ARM_REG_C1_C0_2,0)
            self.cpu.reg_write(UC_ARM_REG_FPEXC,0)
        else:
            self.cpu.reg_write(UC_ARM_REG_C1_C0_2,0xf00000)
            self.cpu.reg_write(UC_ARM_REG_FPEXC,1<<30)

    def OutputDebugStringW(self, ptr, *_):
        self.trace.append(self.text(ptr).strip())
        return 0

    def IsProcessorFeaturePresent(self, feature, *_):
        assert not self.scalar and feature == 0x8000001b
        return int(self.case != 'no-neon')

    def LoadLibraryW(self, path, *_):
        assert self.text(path) == r'\DiskA\Application\NAVI\%s' % ('i30sf9.dll' if self.scalar else 'i30ff9.dll')
        self.loaded = self.case != 'no-dll'
        return self.address if self.loaded else 0

    def GetProcAddressW(self, module, ptr, *_):
        assert self.loaded and module == self.address
        name = self.text(ptr)
        if self.case == 'no-symbol' and name == 'decoder_close':
            return 0
        return self.exports[name]

    def FreeLibrary(self, module, *_):
        assert self.loaded and module == self.address
        self.loaded = False
        return 1

    def LocalAlloc(self, flags, size, *_):
        assert not flags and size in (4194304,768000)
        if (self.case == 'no-arena' and size == 4194304) or (self.case == 'no-output' and size == 768000):
            return 0
        addr = 0x40000000 if size == 4194304 else 0x41000000
        self.cpu.mem_map(addr, (size+4095)&~4095)
        self.allocations[addr] = size
        self.peak = max(self.peak,sum(self.allocations.values()))
        return addr

    def LocalFree(self, ptr, *_):
        size = self.allocations.pop(ptr)
        self.cpu.mem_unmap(ptr,(size+4095)&~4095)
        return 0

    def Sleep(self, ms, *_):
        assert ms == 1
        return 0

    def ExitThread(self, code, *_):
        self.exit = code
        self.cpu.reg_write(UC_ARM_REG_PC, MARK)

    def verify(self, expected):
        # The API mocks do not implement a CE loader. For successful loads
        # exercise the real DLL entry outside the EXE run, on the same CPU.
        attach = self.case != 'no-dll' and (self.case != 'no-neon' or self.load_first)
        if attach:
            assert self.run(self.entry,(self.address,1,0)) == 1
        self.run(self.pe.OPTIONAL_HEADER.AddressOfEntryPoint)
        assert self.exit == expected and self.trace[-1] == f'FF9: rc={expected:02}', self.trace
        assert not self.loaded and self.calls['FreeLibrary'] == int(attach)
        if attach:
            assert self.run(self.entry,(self.address,0,0)) == 1
        assert not self.allocations
        assert self.calls['Sleep'] == self.trace.count('FF9: I420 UYVY match') == (4 if expected == 0 else 0)
        if self.case == 'no-neon':
            assert self.calls['LoadLibraryW'] == int(self.load_first)
            assert self.calls['GetProcAddressW'] == int(self.load_first)*4
            assert not self.calls['LocalAlloc'] and not self.calls['Sleep']
            assert 'FF9: opening' not in self.trace
        print(json.dumps(dict(case=self.case, address=hex(self.address), rc=self.exit, peak=self.peak,
                              opens=self.trace.count('FF9: opening'), matched=self.calls['Sleep'])),flush=True)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('probe',type=Path)
    p.add_argument('rom',type=Path)
    a = p.parse_args()
    if not __debug__:
        p.error('Enable assertions')
    exe = a.probe/'i30aa.exe'
    ident = sha256(exe.read_bytes()).hexdigest()
    assert ident in (EXE,EXE2,SCALAR)
    dll = (a.probe/('i30sf9.dll' if ident == SCALAR else 'i30ff9.dll')).read_bytes()
    assert sha256(dll).hexdigest() == (SOFT_DLL if ident == SCALAR else DLL)
    for case, expected in (('ok',0),('no-neon',10),('no-dll',11),('no-symbol',12),('no-output',13),('no-arena',14),('damaged',15)):
        if ident == SCALAR and case == 'no-neon':
            continue
        Program(exe,dll,a.rom,0x34000000,case).verify(expected)
    Program(exe,dll,a.rom,0x37000000,'ok').verify(0)
