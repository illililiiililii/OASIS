"""Post one command into a detached .061 ARM boot queue. No synthetic DSP reply."""
from pathlib import Path
from hashlib import sha256
from struct import unpack_from
import pefile
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_PC

from oasis_mmu_boot import QUEUE, MAIL, SHA, check, replay
from verify_gd13my_bridge10 import Bridge, BASE, DEVICE, SP, STOP


class Sender(Bridge):
    def hook(self, c, pc, size, user):
        site = pc - BASE
        if site == 0x256f2c or 0x258920 <= site <= 0x258950 or 0x2589bc <= site <= 0x2589f8:
            if site == 0x258948:
                check(c.reg_read(UC_ARM_REG_R0 + 3) == MAIL + 0x40, 'mailbox channel')
                self.message = c.reg_read(UC_ARM_REG_R0 + 2)
            return
        super().hook(c, pc, size, user)

    def call(self, start, *args):
        c = self.c
        for i, v in enumerate(args):
            c.reg_write(UC_ARM_REG_R0+i, v)
        c.reg_write(UC_ARM_REG_LR, STOP)
        c.reg_write(UC_ARM_REG_SP, SP)
        c.emu_start(BASE + start, STOP, count=5000)
        check(c.reg_read(UC_ARM_REG_PC) == STOP, 'ARM budget')
        check(c.reg_read(UC_ARM_REG_R0) == int(start == 0x2562d8), 'ARM allocator or send failure')


def _load(queue, pa, bridge):
    raw = Path(bridge).read_bytes()
    check(sha256(raw).hexdigest() == SHA, 'unexpected bridge')
    check(len(queue) == 65536, 'size')
    s = Sender(pefile.PE(data=raw).get_memory_mapped_image())
    s.c.mem_map(QUEUE, len(queue))
    # MAIL overlaps Bridge.STOP in its data page.
    s.c.mem_write(QUEUE, bytes(queue))
    check(s.word(QUEUE+0x38) == pa and s.word(QUEUE+12) == MAIL, 'unexpected queue')
    return s


def receive(queue, pa, word, bridge):
    """Consume one pending RX descriptor using the stock ARM reader and IRQ ack.

    Supply the actual word written to mailbox 1. Return the raw descriptor.
    The caller validates the tag, extent and payload address before use.
    """
    s = _load(queue, pa, bridge)
    n = s.word(QUEUE+0x54)
    check(0 < n <= 4 and s.word(QUEUE+0x4c) in range(0x1068, 0x1098, 12), 'RX queue')
    s.put(MAIL+0xc4, 1)
    s.put(MAIL+0x44, word)
    s.call(0x256fa8, QUEUE, DEVICE+0x5000, DEVICE+0x5010)
    check(s.word(DEVICE+0x5010) == word and s.word(MAIL+0x100) == 4, 'mailbox ack')
    check(s.word(QUEUE+0x54) == n-1, 'RX count')
    queue[:] = bytes(s.c.mem_read(QUEUE, len(queue)))
    return unpack_from('<III', s.c.mem_read(DEVICE+0x5000, 12))


def post(queue, pa, data, bridge=Path('D:/gd13my-h264-neon/build/ti-codec-static/rom/dsp_bridge.dll'), channel=0, reuse=None):
    """Return (mailbox word, first RX descriptor offset), not a completion."""
    check(2 <= len(data) <= 1024 and not len(data)%2, 'size')
    s = _load(queue, pa, bridge)
    check(s.word(QUEUE+0x24) == 0 and s.word(QUEUE+0x54) == 0, 'pending command')
    s.put(BASE+0x25a300, QUEUE)
    pair = BASE+0x25a290
    if reuse is None:
        s.call(0x257064, QUEUE, 0x400, pair, pair+4)
    else:
        # Explicit only after consuming the preceding reply in this offline run.
        check(reuse == 0xc68 and s.word(QUEUE+0x98) == 0xbc8, 'not the stock first allocation')
        s.put(pair, QUEUE+reuse, pa+reuse)
    offset = s.word(pair) - QUEUE
    check(0 <= offset <= 0x1068-1024 and s.word(pair+4) == pa+offset, 'alias')
    entry = s.word(QUEUE+0x20)
    s.c.mem_write(DEVICE+0x6000, data)
    s.put(DEVICE+0x5000, channel, DEVICE+0x6000, len(data))
    s.call(0x2562d8, 0, DEVICE+0x5000)
    check(s.word(QUEUE+0x24) == 1, 'TX count')
    check(unpack_from('<III', s.c.mem_read(QUEUE+entry, 12)) ==
          (int.from_bytes(data[:2], 'little'), len(data)//2, pa+offset), 'descriptor')
    check(s.c.mem_read(QUEUE+offset, len(data)) == data, 'payload')
    queue[:] = bytes(s.c.mem_read(QUEUE, len(queue)))
    return s.message, s.word(QUEUE+0x4c)


if __name__ == '__main__':
    import ctypes
    import sys
    bridge = Path(sys.argv[1])
    raw = bridge.read_bytes()
    check(sha256(raw).hexdigest() == SHA, 'unexpected bridge')
    for pa in (0x60100000, 0x60210000):
        q = (ctypes.c_uint8 * 65536)()
        header = bytes.fromhex(replay(pefile.PE(data=raw).get_memory_mapped_image(), pa)['queue_header_hex'])
        q[:len(header)] = header
        print(post(q, pa, bytes.fromhex('000a0400'), bridge), bytes(q[0x68:0x74]).hex())
