"""Use the .061 video dispatcher with offline DSP queue transactions."""
from hashlib import sha256
from struct import unpack
import pefile
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC
from verify_gd13my_cap11 import Capability
from verify_gd13my_vid10 import BASE, DEVICE, REQUEST, INIT, DECODE


def dispatcher(args, transact):
    class Video(Capability):
        def hook(self, c, pc, size, user):
            if pc != BASE + 0xe144:
                return super().hook(c, pc, size, user)
            sp = c.reg_read(UC_ARM_REG_SP)
            tx, n, slot = unpack('<3I', c.mem_read(c.reg_read(UC_ARM_REG_R0+2), 12))
            rx, m, other = unpack('<3I', c.mem_read(self.word(sp), 12))
            if slot != other or c.reg_read(UC_ARM_REG_R0+1) != 0x228080:
                raise ValueError('unexpected transaction')
            reply = transact(bytes(c.mem_read(tx, n)), bytes(c.mem_read(rx, m)), slot)
            c.mem_write(rx, reply)
            c.reg_write(UC_ARM_REG_R0, 1)
            c.reg_write(UC_ARM_REG_PC, c.reg_read(UC_ARM_REG_LR))

    raw = args.bridge.with_name('videodev.dll').read_bytes()
    if sha256(raw).hexdigest() != '8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf':
        raise ValueError('wrong video driver')
    v = Video(pefile.PE(data=raw).get_memory_mapped_image())
    v.set(BASE+0xf0bc, DEVICE+0x400)
    v.set(DEVICE+0x400, 0x999)
    return v


def drive(args, transact, inputs, *, video=None):
    v = dispatcher(args, transact) if video is None else video
    w, h = args.width, (args.height + 15) & ~15
    v.set(REQUEST, 6, 0, w, h, 0, w, h, 2*w)
    result = dict(init=v.io(INIT), status=v.word(REQUEST+4), used=v.used())
    if result['init'] != (1, 0):
        return result
    result['responses'] = []
    def decode(size):
        v.set(REQUEST+0x20, 0x83600000, 0, size, 0x83700000)
        ok = v.io(DECODE)
        result['responses'].append(dict(io=ok, status=v.word(REQUEST+4),
                                        consumed=v.word(REQUEST+0x38),
                                        flag=v.word(REQUEST+0x3c), submitted=size))
        return result['responses'][-1]

    if getattr(args, 'dmb_driver', None):
        result['markers'] = args.dmb_driver(inputs, decode)
    else:
        for size in inputs:
            reply = decode(size)
            if reply['io'] != (1, 0) or reply['status']:
                break
    return result
