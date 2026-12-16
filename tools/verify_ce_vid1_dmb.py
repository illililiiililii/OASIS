"""Replay the .061 DMB request builders and compare to the linked AA request bytes."""

import argparse
from hashlib import sha256
from pathlib import Path
from struct import pack, unpack

import pefile
from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_ARM, Uc
from unicorn.arm_const import (UC_ARM_REG_FP, UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0,
                               UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3, UC_ARM_REG_R7, UC_ARM_REG_SP)

import emulate_ce_usb
from inspect_gd13my_dsp import TABLE_VA, inventory
from verify_ce_vid1_matrix import StreamProbe, fixture
from verify_ce_vid1_video import CLEANUP, DECODE, INIT, INPUT, OUTPUT


DMB_HASH = 'ef49d83e77d0430510b85d38656550449b144383c1dfaca6faffeedb885d023f'
DDI_HASH = 'd451441d07fbcf9c8feb8914ee43e58d8a07dcad7bbe75210233953fc5d2564b'
WORK, SP, END = 0x20000000, 0x20006000, 0x20007000
DDI = 0xc08e0000
ARGS = UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3
REQUEST, SURFACE = 0xb11c90, 0x79a848


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f'Unrecognized input {path}')
    return data


def call(cpu, start, *args, stop=END):
    for reg, value in zip(ARGS, args):
        cpu.reg_write(reg, value)
    cpu.reg_write(UC_ARM_REG_SP, SP)
    cpu.reg_write(UC_ARM_REG_LR, END)
    cpu.emu_start(start, stop, count=2048)
    assert cpu.reg_read(UC_ARM_REG_PC) == stop
    return cpu.reg_read(UC_ARM_REG_R0)


def intercept(cpu, address, handler):
    def invoke(cpu, _, _size, _data):
        value = handler(*(cpu.reg_read(reg) for reg in ARGS))
        cpu.reg_write(UC_ARM_REG_R0, value)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))
    cpu.hook_add(UC_HOOK_CODE, invoke, begin=address, end=address)


def escape_tests(section):
    # Exercise only this driver's escape dispatch. No real display or GDI.
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(WORK, 0x8000)
    cpu.mem_map(DDI, 0x40000)
    cpu.mem_write(DDI + 0x1000, section)
    calls = []
    intercept(cpu, DDI + 0x2ef08, lambda *_: 0)  # security cookie epilogue
    intercept(cpu, DDI + 0x3dbc, lambda _, value, *_args: calls.append(value) or 0)
    for code, size, expected in ((0x18a94, 4, 1), (0x18a9c, 8, 0)):
        cpu.mem_write(SP, pack('<III', WORK + 0x800, 0, 0))
        cpu.mem_write(WORK + 0x800, pack('<II', 1, 1))
        result = call(cpu, DDI + 0x43dc, WORK, 0, code, size)
        assert result == expected
        print(f'ddi 43dc, escape {code:x}, input {size}, result {result}')
    assert calls == [0x30000001]


def bridge_tests(raw):
    # Driver table iteration with the actual writes stopped at the boundary.
    description = inventory(raw)
    image = pefile.PE(data=raw).get_memory_mapped_image()
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x10000000, (len(image) + 4095) & ~4095)
    cpu.mem_write(0x10000000, image)
    cpu.mem_map(WORK, 0x8000)
    segments = []

    def record(source, size, destination, _):
        assert 0x10000000 <= source < 0x10000000 + len(image)
        assert 0 < size <= len(image)
        segments.append((hex(destination), size, sha256(cpu.mem_read(source, size)).hexdigest()))
        return 1

    intercept(cpu, 0x10258fa4, lambda address, *_: address)
    intercept(cpu, 0x10257154, record)
    assert call(cpu, 0x10257530, TABLE_VA) == 1
    assert segments == [(hex(int(s['destination'], 16)), s['size_bytes'], s['sha256'])
                        for s in description['segments']]
    print(f"InitShuttle boundary: {len(segments)} segments, {description['payload_bytes']} bytes")

    # Test dispatch only. No mailbox, physical memory, hardware or firmware runs.
    commands = []

    def run(_device, src, dst, _):
        commands.append((unpack('<III', cpu.mem_read(src, 12)), unpack('<III', cpu.mem_read(dst, 12))))
        return 1

    intercept(cpu, 0x1025590c, run)
    errors = []
    intercept(cpu, 0x10258c20, lambda error, *_: errors.append(error) or 0)
    for cmd_size, reply_size in ((0xe0, 0xc), (0x40, 0x30)):
        tx = WORK + 0x1000, cmd_size, 3
        rx = WORK + 0x2000, reply_size, 3
        cpu.mem_write(WORK + 0x100, pack('<III', *tx))
        cpu.mem_write(WORK + 0x200, pack('<III', *rx))
        for in_len, out_len in ((12, 12), (8, 12), (12, 8)):
            cpu.mem_write(SP, pack('<IIII', WORK + 0x200, out_len, 0, 0))
            ok = call(cpu, 0x10255ba4, WORK, 0x228080, WORK + 0x100, in_len)
            assert ok == int(in_len == out_len == 12)
        assert commands[-1] == (tx, rx)
    assert len(commands) == 2 and errors == [0x57] * 4
    print('DSP_IOControl accepted both 12-byte descriptor pairs, rejected four short cases')


def compare(image, build, width, height):
    packets, _ = fixture(width, height, 'baseline', 30, 1500)
    aa = StreamProbe(build, 'normal', width, height)
    decoder = aa.open_decoder()
    assert decoder and aa.send(decoder, packets[0]) == 1
    aa.call('i30_video_close', decoder)
    assert [cmd for cmd, _ in aa.requests] == [INIT, DECODE, CLEANUP]
    def check(cpu, command, ptr, count, index):
        expected, request = aa.requests[index]
        assert command == expected
        fields = (0, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 29, 30, 31, 32, 99)
        dmb_fields = unpack('<139I', cpu.mem_read(ptr, count))
        aa_fields = unpack('<139I', request)
        for field in fields:
            assert dmb_fields[field] == aa_fields[field], (command, field, dmb_fields[field], aa_fields[field])
        if command == INIT:
            cpu.mem_write(ptr + 0x74, pack('<I', 3))
        return 0

    events = requests(image, width, height, len(packets[0]), check)
    print(f'{width}x{height}: 16 request words per operation matched, {events}')


def requests(image, width, height, size, dispatch, src=INPUT, dest=OUTPUT, repeat=1):
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.mem_map(0x10000, (len(image) + 4095) & ~4095)
    cpu.mem_write(0x10000, image)
    cpu.mem_map(WORK, 0x8000)
    cpu.mem_write(0x77b3b4, pack('<III', 0, 0x42, 0))
    cpu.mem_write(0x272710, pack('<IIII', 0, 6, width, height))
    cpu.mem_write(0xe7348, pack('<HHH', 30, 0, 4))  # DMB signal gate
    cpu.mem_write(0xa112c, bytes(8))
    cpu.mem_write(0xb12028, bytes(1))
    cpu.mem_write(0xb1200c, bytes(8))
    cpu.mem_write(REQUEST, bytes(556))
    cpu.mem_write(0x1015f4, bytes(4))
    cpu.mem_write(0xb11f6c, bytes(4))
    events = []

    def display(*_):
        # Supply the descriptor only. No actual DirectDraw or surfaces.
        events.append('DDraw')
        cpu.mem_write(SURFACE + 8, pack('<III', height, width, width * 2))
        cpu.mem_write(SURFACE + 0x20, pack('<I', dest))
        return 0

    def escape(dc, code, length, data):
        assert (dc, code, length) == (1, 0x18a9c, 8)
        assert cpu.mem_read(data, 8) == pack('<II', 1, 1)
        events.append('ExtEscape')
        return 0

    def ioctl(handle, command, ptr, count):
        assert (handle, ptr, count) == (0x42, REQUEST, 556)
        out, length, written, async_ptr = unpack('<4I', cpu.mem_read(cpu.reg_read(UC_ARM_REG_SP), 16))
        assert (length, written, async_ptr) == (4, 0, 0)
        result = dispatch(cpu, command, ptr, count, len(events)-2)
        events.append(command)
        cpu.mem_write(out, pack('<I', result))
        return 1

    for address in (0x45fa0, 0x46020, 0x46230):
        intercept(cpu, address, lambda *_: 0)
    intercept(cpu, 0x45fc0, lambda *_: 1)
    intercept(cpu, 0x57310, display)
    intercept(cpu, 0x45fb0, escape)
    intercept(cpu, 0x46150, ioctl)
    assert call(cpu, 0x57d30) == 1
    # Enter the frame preparation block with the local values after LockOverlay.
    frame = WORK + 0x1000
    for _ in range(repeat):
        cpu.reg_write(UC_ARM_REG_R7, SURFACE)
        cpu.reg_write(UC_ARM_REG_FP, frame)
        cpu.mem_write(frame - 0xf8, pack('<III', src, 0, size))
        assert call(cpu, 0x5b8d8, stop=0x5b978) == 0
    assert call(cpu, 0x55a64, REQUEST) == 0
    assert events == ['DDraw', 'ExtEscape', INIT] + [DECODE]*repeat + [CLEANUP]
    return events


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run ARM checks with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('bridge', type=Path)
    parser.add_argument('dmb', type=Path)
    parser.add_argument('ddi_section', type=Path, help='Expanded .061 ddi.dll section at RVA 0x1000')
    parser.add_argument('--rom-exports', type=Path, default=emulate_ce_usb.FORMAT)
    args = parser.parse_args()
    emulate_ce_usb.FORMAT = args.rom_exports.resolve(strict=True)
    bridge_tests(args.bridge.read_bytes())
    escape_tests(checked(args.ddi_section, DDI_HASH))
    image = pefile.PE(data=checked(args.dmb, DMB_HASH)).get_memory_mapped_image()
    for size in ((320, 240), (352, 288), (720, 480), (800, 480)):
        compare(image, args.build, *size)
