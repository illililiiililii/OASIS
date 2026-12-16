"""Static ARM control flow check, no guest, registers or API emulation."""
from pathlib import Path
from argparse import ArgumentParser
from oasis_dmb24 import Arm, DDI, checked


def audit(path):
    a = Arm(checked(path, DDI), 0x1000)

    def expect(pc, expected):
        ins = next(a.cpu.disasm(a.image[pc-a.base:pc-a.base+4], pc))
        if ins.mnemonic + ' ' + ins.op_str != expected:
            raise ValueError(hex(pc))

    def literal(pc, offset, name):
        expect(pc, f'ldr r0, [pc, #{hex(offset)}]')
        addr = a.word(pc+8+offset) - 0xc08e0000 - a.base
        if addr < 0 or not a.image[addr:].startswith(name.encode('utf-16le')):
            raise ValueError(name)

    literal(0x638c, 0x64, 'ERROR: Sync Lost - FRAMEDONE wait timeout!')
    literal(0x6540, 0xe8, 'SyncLostIst: Reset Display Subsystem')
    literal(0x6554, 0xd0, 'SyncLostIst: Restore Registers')
    for pc, word in {
        0x6340:'mov r4, #0x1f4', 0x6358:'ldr r3, [r5, #0x18]',
        0x635c:'tst r3, #1', 0x6360:'bne #0x6394',
        0x6364:'cmp r4, #0', 0x6368:'beq #0x638c',
        0x6374:'ldr r3, [r5, #0x18]', 0x6378:'sub r4, r4, #1',
        0x637c:'tst r3, #1', 0x6380:'beq #0x6364',
        0x6384:'cmp r4, #0', 0x6388:'bne #0x6394',
        0x6390:'bl #0x2cf48', 0x6394:'ldr r3, [r5, #0x18]',
        0x63ac:'str r3, [r6, #0x10]', 0x63f0:'bx lr',
        0x6550:'bl #0x6330', 0x6558:'bl #0x2cf48',
        0x6574:'bl #0x5f54',
    }.items():
        expect(pc, word)
    # Exhaustive aligned unconditional A32 BL encodings in this image only.
    calls = [p for p in range(a.base, a.base+len(a.image)-3, 4)
             if a.word(p) == (0xeb000000 | (((0x6330-p-8)//4) & 0xffffff))]
    if calls != [0x6550]:
        raise ValueError(calls)
    print('DDI .061: BL 6550; bit-set -> 6394, timeout -> 638c -> log -> 6394; restore follows')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, nargs='?',
                        default=Path('D:/gd13my-h264-neon/build/dsp-frame-contract/ddi.dll.1000.bin'))
    audit(parser.parse_args().image)
