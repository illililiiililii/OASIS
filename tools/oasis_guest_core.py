"""Read-only media WinCE .061 boot bench, volatile eMMC writes only."""
import argparse
from pathlib import Path
import struct
from view_gd13my import WindowedRun, IgnoreViewerMessages, DISK_START_LBA
from tempfile import TemporaryDirectory
from queue import SimpleQueue
from threading import Event
from gd13my_mmio import ReadOnlyHsMmc
from dsp_boot17 import DIGEST
from hashlib import sha256

from oasis_stock_core import execute, BASE, SIZE


class Bench(WindowedRun):
    session = None
    queue_pa = None
    reply = None
    pending = False
    enabled = 0
    acknowledged = 0
    received = 0

    def queue_entry(self, offset, start):
        index = int.from_bytes(self.cpu.mem_read(self.queue_pa+offset, 4), 'little')
        if index not in range(start, start+48, 12):
            raise ValueError(('ring index', hex(index)))
        return struct.unpack('<III', self.cpu.mem_read(self.queue_pa+index, 12))

    def irq_pending(self):
        return bool(self.pending and self.enabled & 4)

    def read_mmio(self, cpu, offset, size, target):
        if target[0] == 0x48094000 and size == 4:
            if offset == 0x100:
                return 4 if self.pending else 0
            if offset == 0xc4:
                return int(self.reply is not None)
            if offset == 0x44 and self.reply is not None:
                value, self.reply = self.reply, None
                self.received += 1
                return value
        return super().read_mmio(cpu, offset, size, target)

    def write_mmio(self, cpu, offset, size, value, target):
        if target[0] == 0x5d000000 and size == 4:
            if offset == 0x10 and value & 2:
                self.tlb = []
            if offset == 0x54 and value == 1:
                bank = target[2]
                self.tlb.append((bank.read(0x58,4), bank.read(0x5c,4), bank.read(0x50,4)))
        if target[0] == 0x48094000 and size == 4:
            print('mail', hex(offset), hex(value), flush=True)
            if offset == 0x10 and value & 2:
                if self.session:
                    self.session.close()
                self.session = self.queue_pa = self.reply = None
                self.pending = False
                self.enabled = 0
            if offset == 0x104:
                self.enabled = value
            if offset == 0x100 and value & 4:
                if self.pending and self.reply is None:
                    self.acknowledged += 1
                self.pending = False
            if offset == 0x40:
                if self.session is None:
                    self.queue_pa = value
                else:
                    if self.reply is not None:
                        raise ValueError('pending response')
                    tag, words, addr = self.queue_entry(0x1c, 0x68)
                    if not self.queue_pa <= addr < addr+words*2 <= self.queue_pa+65536:
                        raise ValueError('invalid command span')
                    print('tx', hex(tag), words, hex(addr), flush=True)
                    self.reply = self.session.send(value)
                    self.pending = True
                    answer, count, va = self.queue_entry(0x4c, 0x1068)
                    base = int.from_bytes(self.cpu.mem_read(self.queue_pa+8, 4),'little')
                    if answer != tag | 0x4000 or not base <= va < va+2*count <= base+65536:
                        raise ValueError(('invalid reply',hex(answer),count,hex(va)))
                    print('firmware reply',hex(answer),count,hex(va-base),flush=True)
        super().write_mmio(cpu, offset, size, value, target)

    def poll_devices(self, cpu):
        super().poll_devices(cpu)
        if self.clock_ticks() > self.options.ticks or self.acknowledged >= 2:
            cpu.emu_stop()
        pa = self.queue_pa
        if not pa or self.session or bytes(cpu.mem_read(BASE+0x800,4)) != bytes.fromhex('7856cdab'):
            return
        loaded = bytearray(cpu.mem_read(BASE, SIZE))
        loaded[0x800:0x808] = bytes(8)
        if sha256(loaded).hexdigest() != DIGEST:
            raise ValueError('unrecognized guest image')
        if pa & 65535 or not self.contains_ram(pa,65536) or not 0x80000000 <= pa < 0x82800000:
            raise ValueError('queue PA')
        if struct.unpack('<II',cpu.mem_read(pa+0x38,8)) != (pa,0x48094000):
            raise ValueError('queue descriptor')
        expected = [(0x4809400e,0x48094040,0), (pa|13,pa|0x1c0,16)]
        for i in range(4):
            addr = BASE+(i<<20)
            expected.append((addr|12,addr|64,(i+2)<<4))
        if self.tlb[:6] != expected:
            raise ValueError(('unverified boot TLB', self.tlb[:6]))
        self.options.pa = pa
        self.session = execute(self.options,cpu)
        next(self.session)
        print('alive',self.clock_ticks(),bytes(cpu.mem_read(BASE+0x800,8)).hex(),flush=True)


def main(args):
    with args.disk.open('rb') as disk, TemporaryDirectory() as tmp:
        first = DISK_START_LBA
        card = ReadOnlyHsMmc(disk,first_lba=first,writable_lbas=(first,first+args.disk.stat().st_size//512))
        machine = Bench(args.image.read_bytes(),card,IgnoreViewerMessages(), SimpleQueue(),
                        Event(),Event(),Path(tmp)/'boot',display_mode=2,auto_calibrate=True)
        machine.options = args
        machine.tlb = []
        machine.irq_controller.sources[26] = machine
        machine.irq_controller._irq_checks = None
        machine.next_poll_units = 0
        try:
            machine.run(instructions=0, seconds=300)
        finally:
            if machine.session:
                machine.session.close()
        irq = machine.irq_counts.get(26, 0)
        print('ticks', machine.clock_ticks(), 'IRQ26', irq, 'reads', machine.received,
              'acks', machine.acknowledged)
        print([x for x in bytes(machine.uart.output).splitlines() if b'DSP' in x or b'TDMB' in x][-6:])
        uart = bytes(machine.uart.output)
        if uart.count(b'ProcessVersionRsp::DSP Version major:6 minor:2 point:61') != 2 or b'DSP Version FAILED' in uart:
            raise RuntimeError('firmware version not confirmed by TDMB')
        if irq < 2 or machine.received != 2 or machine.acknowledged != 2:
            raise RuntimeError('guest did not acknowledge both mailbox replies')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('--disk','--image','--bridge','--lib'):
        p.add_argument(key,type=Path,required=True)
    p.add_argument('--ticks', type=int, default=150*32768)
    p.set_defaults(model=True, follow=True, explore=True, low=False)
    main(p.parse_args())
