"""Run .061 VID_IOControl allocation and free on Unicorn ARM with synthetic OS failures."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack
from time import perf_counter

import pefile
from unicorn import Uc, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_ARM
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_SP,
                               UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)

PIN = '8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf'
BASE, HANDLE, REQ, HEAP, STOP = 0x10000000, 0x20000000, 0x20000100, 0x20001000, 0x20008000
POOL, PA, TOTAL, BYTES = BASE+0xf0c4, 0x83600000, 0x600000, 800*480*2
VA, STEP, PROCESS = 0x50000000, 0x100000, 0x1234
ALLOC, FREE = 0x220800, 0x220804
REGS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)
APIS = {0xe1b4: 'VirtualSetAttributes', 0xe194: 'VirtualFreeEx', 0xe1c4: 'VirtualCopyEx'}


class Trial:
    def __init__(self, image, fault):
        self.cpu = cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        cpu.mem_map(BASE, (len(image)+4095) & ~4095)
        cpu.mem_write(BASE, image)
        cpu.mem_map(HANDLE, 0x10000)
        cpu.mem_write(HANDLE, pack('<I', 0x76696449))
        self.fault = fault
        self.failed = False
        self.blocks = set()
        self.reserved = {}
        self.next_va = VA
        self.next_block = HEAP
        self.locked = False
        # Only thunk addresses are intercepted. All pool list operations,
        # dispatcher branches and BOOL conversions come from the pinned DLL.
        for site in (*APIS, 0xe0d4, 0xe0f4, 0xe1a4, 0xe1d4, 0xe628, 0xe638):
            cpu.hook_add(UC_HOOK_CODE, self.stub, begin=BASE+site, end=BASE+site)
        assert self.call(0xd6f0, POOL, PA, TOTAL, 0) == 1
        assert self.nodes() == [(PA, TOTAL, 0)]

    def stub(self, cpu, address, size, unused):
        site = address - BASE
        a, b, c, d = map(cpu.reg_read, REGS)
        e, f = unpack('<2I', cpu.mem_read(cpu.reg_read(UC_ARM_REG_SP), 8))
        fail = site in APIS and APIS[site] == self.fault and not self.failed
        self.failed |= fail
        result = int(not fail)
        if site == 0xe628:
            assert a == 0x1c and self.next_block < STOP-1024
            result = self.next_block
            self.blocks.add(result)
            self.next_block += 32
        elif site == 0xe638:
            self.blocks.remove(a)
        elif site in (0xe0d4, 0xe0f4):
            assert a == BASE+0xf0a8 and self.locked == (site == 0xe0d4)
            self.locked = not self.locked
        elif site == 0xe1a4:
            result = PROCESS
        elif site == 0xe1d4:
            assert (a,b,c,d,e) == (PROCESS,0,BYTES,0x2000,1)
            result = self.next_va
            self.reserved[result] = None
            self.next_va += STEP
        elif site == 0xe1c4:
            assert (a,c,e,f) == (PROCESS,0x42,BYTES,0x604) and self.reserved[b] is None
            if not fail:
                self.reserved[b] = d << 8
        elif site == 0xe1b4:
            assert (b,c,d,e) == (BYTES,4,0xc,0) and self.reserved[a] is not None
        elif site == 0xe194:
            assert (a,c,d) == (PROCESS,0,0x8000) and b in self.reserved
            if not fail:
                del self.reserved[b]
        else:
            raise AssertionError(site)
        cpu.reg_write(UC_ARM_REG_R0, result)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def call(self, rva, *args):
        cpu = self.cpu
        for reg, arg in zip(REGS, args, strict=True):
            cpu.reg_write(reg, arg)
        cpu.reg_write(UC_ARM_REG_LR, STOP)
        cpu.reg_write(UC_ARM_REG_SP, STOP)
        cpu.emu_start(BASE+rva, STOP, count=512)
        assert cpu.reg_read(UC_ARM_REG_PC) == STOP and not self.locked
        return cpu.reg_read(UC_ARM_REG_R0)

    def ioctl(self, cmd, va=0, pa=0):
        self.cpu.mem_write(REQ, pack('<3I', va, pa, BYTES))
        result = self.call(0x9cd0, HANDLE, cmd, REQ, 12)
        return result, *unpack('<2I', self.cpu.mem_read(REQ, 8))

    def nodes(self):
        node, = unpack('<I', self.cpu.mem_read(POOL+16, 4))
        out, previous = [], 0
        while node:
            assert node in self.blocks and len(out) < len(self.blocks)
            prev, nxt, _, start, count, va, _ = unpack('<7I', self.cpu.mem_read(node, 28))
            assert prev == previous
            out.append((start, count, va))
            previous, node = node, nxt
        assert len(out) == len(self.blocks) and sum(r[1] for r in out) == TOTAL
        return out

    def verify(self):
        first = self.ioctl(ALLOC)
        split = [(PA, BYTES, VA), (PA+BYTES, TOTAL-BYTES, 0)]
        assert self.nodes() == split
        freed = None
        if self.fault == 'VirtualCopyEx':
            assert first == (0,0,0) and self.reserved == {VA:None}
        else:
            assert first == (1,VA,PA) and self.reserved == {VA:PA}
            freed, _, _ = self.ioctl(FREE, VA, PA)
            assert freed == 1 and self.nodes() == [(PA, TOTAL, 0)]
            assert self.reserved == ({VA:PA} if self.fault == 'VirtualFreeEx' else {})
        after = self.nodes()
        second = self.ioctl(ALLOC)
        assert self.failed == bool(self.fault)
        expected = ((PA+BYTES+4095) & ~4095) if self.fault == 'VirtualCopyEx' else PA
        assert second == (1, VA+STEP, expected) and self.reserved[VA+STEP] == expected
        assert self.ioctl(FREE, *second[1:])[0] == 1 and self.nodes() == after
        return dict(fault=self.fault, alloc1=first[0], free1=freed,
                    remaining_first_node=bool(after[0][2]), alloc2_va=hex(second[1]),
                    alloc2_pa=hex(second[2]), model_old_va_reserved=VA in self.reserved,
                    model_old_va_points_to_alloc2=self.reserved.get(VA) == second[2])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--driver', type=Path,
                   default=Path('D:/gd13my-h264-neon/build/ti-codec-static/rom/videodev.dll'))
    args = p.parse_args()
    raw = args.driver.read_bytes()
    if not __debug__ or sha256(raw).hexdigest() != PIN:
        p.error('require assertions and the unmodified .061 videodev.dll')
    image = pefile.PE(data=raw, fast_load=True).get_memory_mapped_image()
    start = perf_counter()
    rows = [Trial(image, fault).verify() for fault in (None, *APIS.values())]
    print(json.dumps(dict(scope='ARM only, modeled OS calls', tests=rows,
                          unit_ms=round(1000*(perf_counter()-start), 2)), indent=2))
