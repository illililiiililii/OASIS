"""Read-only .061 DMB, VID and DDI contract checks. No guest, device or code execution."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
import pefile

DMB = 'ef49d83e77d0430510b85d38656550449b144383c1dfaca6faffeedb885d023f'
VID = '8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf'
DDI = 'd451441d07fbcf9c8feb8914ee43e58d8a07dcad7bbe75210233953fc5d2564b'
ROM = '061fc6f8451141395ffcfed0e110f238f62215d1ccb5f29a58ea83fbb1fac9c9'


def checked(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f'wrong .061 input: {path}')
    return data


class Arm:
    def __init__(self, data, base, names=None):
        self.base, self.cpu, self.imports = base, Cs(CS_ARCH_ARM, CS_MODE_ARM), {}
        if names is None:
            self.image = data
        else:
            pe = pefile.PE(data=data, fast_load=True)
            pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT']])
            self.image = pe.get_memory_mapped_image()
            for module in pe.DIRECTORY_ENTRY_IMPORT:
                if module.dll.lower() == b'coredll.dll':
                    self.imports.update({sym.address: names.get(sym.ordinal) for sym in module.imports})

    def word(self, address):
        return unpack_from('<I', self.image, address-self.base)[0]

    def check(self, start, block):
        for index, expected in enumerate(block.split(';')):
            address = start+4*index
            off = address-self.base
            op, = self.cpu.disasm(self.image[off:off+4], address)
            actual = op.mnemonic+' '+op.op_str
            if actual != expected.strip():
                raise ValueError(f'{address:#x}: {actual}, expected {expected}')

    def literal(self, address, reg, expected):
        word = self.word(address)
        if word >> 12 != 0xe59f0+reg or self.word(address+8+(word & 4095)) != expected:
            raise ValueError(f'unexpected ARM literal at {address:#x}')

    def message(self, pc, key):
        # Resolve the literal pool and then the linked UTF-16 message, all on disk.
        offset = self.word(pc) & 4095
        va = self.word(pc+8+offset)
        self.literal(pc, 0, va)
        if key.encode('utf-16le') not in self.image[va-self.base:va-self.base+180]:
            raise ValueError(f'unexpected message at {pc:#x}')

    def api(self, thunk, name):
        self.check(thunk, 'ldr ip, [pc, #4]; ldr ip, [ip]; bx ip')
        if self.imports[self.word(thunk+12)] != name:
            raise ValueError(f'unexpected import at {thunk:#x}')


def handoff(d, v):
    for t, name in ((0x460e0, 'CloseHandle'), (0x460f0, 'CreateFileW'), (0x46150, 'DeviceIoControl'),
                    (0x46220, 'LeaveCriticalSection'), (0x46230, 'EnterCriticalSection'),
                    (0x9b810, 'DeleteCriticalSection'), (0x9b820, 'InitializeCriticalSection')):
        d.api(t, name)
    for pc, call in ((0x512dc, 0x9b820), (0x50b68, 0x9b810), (0x3f7c4, 0x46230),
                     (0x3f828, 0x46220), (0x3f85c, 0x46230), (0x3f8cc, 0x46220)):
        d.literal(pc, 0, 0xe70d4)
        d.check(pc+4, f'bl #{call:#x}')
    d.literal(0x3f7cc, 3, 0x9d2bc)
    d.literal(0x3f864, 3, 0x9d2bc)
    d.check(0x3f7d0, 'ldr r3, [r3]; cmp r3, #0; beq #0x3f814')
    d.check(0x3f868, 'ldr r3, [r3]; cmp r3, #0; beq #0x3f8b8')
    d.check(0x3f7dc, 'bl #0x5549c; cmn r0, #1; bne #0x3f814; mov r0, #0; bl #0x52578')
    d.check(0x5257c, 'bl #0x56508')
    d.literal(0x56510, 4, 0x77b3b4)
    d.literal(0x56514, 0, 0x22e5c)
    d.check(0x56528, 'mov r3, #0; mov r2, #0; mov r1, #0')
    d.check(0x56540, 'bl #0x460f0; str r0, [r4, #4]')
    d.literal(0x5549c, 3, 0x77b3b8)
    d.check(0x3f898, 'bl #0x5549c; cmn r0, #1; beq #0x3f8b8; bl #0x3f6a0')
    d.check(0x3f6a8, 'ldr r3, [r3, #0x44]; cmp r3, #1; bne #0x3f704')
    d.check(0x3f704, 'ldr r0, [pc, #0x8c]; bl #0x45fa0')
    d.message(0x3f704, 'ArmThread_End not Complete')
    d.message(0x3f770, 'CloseVideoDevHandle Sucessful')
    d.check(0x3f758, 'bl #0x45fa0')
    d.literal(0x3f70c, 4, 0x77b194)
    d.check(0x3f720, 'bl #0x55668; cmp r0, #0; ldrmi r0, [pc, #0x60]; bmi #0x3f758')
    d.literal(0x55690, 1, 0x220804)
    d.check(0x3f75c, 'ldr r0, [pc, #0x20]; bl #0x55a64; ldr r0, [pc, #0x18]; bl #0x56154; bl #0x554ac')
    d.check(0x524c0, 'bl #0x55668; ldr r0, [pc, #0x30]; bl #0x55a64; ldr r0, [pc, #0x28]; bl #0x55c20; bl #0x554ac')
    d.check(0x55a8c, 'mov r3, #0x220000; orr r1, r3, #0x810')
    d.check(0x55ab4, 'bl #0x46150; cmp r0, #0; movne r2, #0; strne r2, [sp, #0x10]')
    d.check(0x55ae8, 'mov r1, #0; str r1, [r4]')
    d.literal(0x56190, 1, 0x220828)
    d.literal(0x55c48, 1, 0x22081c)
    d.literal(0x554b0, 4, 0x77b3b8)
    d.check(0x554b4, 'ldr r0, [r4]; cmn r0, #1; blne #0x460e0; mvn r3, #0; str r3, [r4]')
    d.check(0x53a40, 'bl #0x3f850')
    d.check(0x53b00, 'bl #0x3f7b8; bl #0x5549c; cmn r0, #1')
    d.check(0x5498c, 'bl #0x3f7b8')
    d.check(0x54f5c, 'bl #0x3f850')
    v.api(0x1000e0b4, 'InterlockedIncrement')
    v.api(0x1000e124, 'InterlockedDecrement')
    v.check(0x10009ca4, 'add r0, r6, #4; stm r4, {r3, r6}; str r2, [r4, #8]; str r2, [r4, #0xc]; bl #0x1000e0b4')
    v.check(0x1000a490, 'ldr r3, [r4, #4]; add r0, r3, #4; bl #0x1000e124')
    v.check(0x10009d64, 'mov r3, #0x220000; orr r3, r3, #0x810; cmp r7, r3; beq #0x10009da0')
    v.check(0x10009db8, 'bl #0x1000b2a4')
    v.literal(0x10009ec8, 3, 0x22081c)
    v.check(0x10009ecc, 'cmp r7, r3; beq #0x10009fb8')
    v.check(0x10009fd0, 'bl #0x1000b6a8')
    v.check(0x1000b6d0, 'ldr r3, [r8, #0x18c]')
    v.check(0x1000b6ec, 'ldr r3, [r7, #4]; add r3, r3, r6, lsl #2; ldr r3, [r3, #0x10c]')
    v.literal(0x10009ef0, 3, 0x220828)
    v.check(0x10009ef4, 'cmp r7, r3; beq #0x10009f58')
    v.check(0x10009f70, 'bl #0x1000c4c4')
    v.check(0x1000c4d0, 'ldr r3, [r8, #0xf4]')
    v.check(0x1000c4ec, 'ldr r3, [r7, #4]; add r3, r3, r6, lsl #2; ldr r3, [r3, #0x8c]')
    v.check(0x1000b2cc, 'ldr r3, [r8, #0x74]; sub r6, r3, #1; cmp r6, #0x10; blo #0x1000b2e8')
    v.check(0x1000b2e8, 'ldr r3, [r7, #4]; add r3, r3, r6, lsl #2; ldr r3, [r3, #0x4c]')
    v.check(0x1000b38c, 'ldr r3, [r7, #4]; mov r0, #0; add r3, r3, r6, lsl #2; str r5, [r3, #0x4c]')
    if d.word(0x9d2bc) != 1 or d.image[0x12e5c:0x12e68] != 'VID1:\0'.encode('utf-16le'):
        raise ValueError('unexpected DMB initial data')
    return dict(local_lock='0xe70d4', handle='0x77b3b8', close_result_checked=False,
                viewer_tail=['0x220810', '0x220828'], shutdown_tail=['0x220810', '0x22081c'],
                slot_offsets={'0x220810': ['0x74', '0x4c'], '0x220828': ['0xf4', '0x8c'],
                              '0x22081c': ['0x18c', '0x10c']}, open_counter='device+4')


def display(d, ddi):
    # One live state word feeds Lock and UpdateOverlay. Unlock and Flip use a saved flag.
    d.literal(0x57104, 3, 0xb11f68)
    d.literal(0x57658, 9, 0xb11f68)
    for pc in (0x57118, 0x571d4, 0x57038):
        d.literal(pc, 3, 0x79a918)
    d.check(0x57110, 'ldr r3, [r3]; cmp r3, #0')
    d.check(0x5711c, 'bne #0x57158; mov r2, #0; str r2, [r3]')
    d.check(0x5715c, 'mov r1, #1; str r1, [r3]')
    d.check(0x5719c, 'bl #0x555e8; mov r3, #0x280; str r3, [r5, #0x10]; ldr r3, [r4]; mov r0, #0; str r3, [r5, #0x20]')
    d.check(0x571dc, 'cmp r3, #0; bne #0x57220')
    d.check(0x57214, 'ldr r3, [r3, #0x68]; mov lr, pc; bx r3; mov r0, #0')
    d.check(0x57040, 'cmp r3, #0; bne #0x570cc')
    d.check(0x57664, 'ldr r3, [sb]; beq #0x57744')
    d.check(0x57674, 'cmp r3, #0; str r2, [sl]; bne #0x57734')
    d.check(0x5774c, 'cmp r3, #0; str r7, [r2]; bne #0x5780c')
    d.check(0x576a4, 'ldr r4, [r0, #0x6c]')
    d.check(0x5777c, 'ldr r4, [r0, #0x6c]')
    ddi.check(0x11018, 'movne r3, #0x800000; strne r3, [r0]; cmp r1, #0; movne r3, #0x84000000; strne r3, [r1]; mov r0, #1')
    ddi.check(0xfc94, 'add r1, r4, #0xc; add r0, r4, #8; bl #0x11014; movs r6, r0; beq #0xfdcc')
    ddi.check(0xfd88, 'bl #0x2cd18; ldr r2, [r4, #0xc]; ldr lr, [r4, #8]; mov r8, #0x44; mov r3, r2; mov r1, #0')
    ddi.check(0xfda0, 'str lr, [sp]; mov r7, r0; str sb, [sp, #8]; str r8, [sp, #4]')
    body = list(ddi.cpu.disasm(ddi.image[0xeca4:0xedcc], 0xfca4))
    if (ddi.word(0xfddc) != 0xc08e2720 or len(body)*4 != 0xfdcc-0xfca4
            or any('r6' in op.op_str for op in body)):
        raise ValueError('unexpected DDI error path or saved return register')
    ddi.check(0x2cd94, 'mov r1, #0x228000')
    ddi.check(0x2cdbc, 'orr r1, r1, #0x68')
    ddi.check(0xfdb0, 'bl #0x2cd58; cmp r0, #0; ldreq r0, [pc, #0x1c]; bleq #0x2cf48; mov r0, r7; bl #0x2ce88; str r5, [r4, #4]; mov r0, r6')
    if 'RDRV_DSP_MapMemory() failed'.encode('utf-16le') not in ddi.image[0x1720:0x1760]:
        raise ValueError('unexpected DDI map failure string')
    return dict(live='0xb11f68', latched='0x79a918', unlock_status_forwarded=False,
                ddi_map=['0x84000000', '0x84800000'], ddi_failure_changes_return=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, default=Path('D:/gd13my-h264-neon/build'))
    parser.add_argument('--exports', type=Path, default=Path('D:/GD13MY-Dev-Interim/Tools/phase1-rom.json'))
    args = parser.parse_args()
    rom = json.loads(checked(args.exports, ROM))
    names = {x['ordinal']: x['name'] for x in rom['modules']['coredll.dll']['exports']}
    root = args.build/'dsp-frame-contract'
    d = Arm(checked(root/'GDDTDMB.exe', DMB), 0x10000, names)
    v = Arm(checked(args.build/'ti-codec-static/rom/videodev.dll', VID), 0x10000000, names)
    ddi = Arm(checked(root/'ddi.dll.1000.bin', DDI), 0x1000)
    print(json.dumps(dict(handoff=handoff(d, v), display=display(d, ddi),
                          hardware_verified=False), indent=2))


if __name__ == '__main__':
    main()
