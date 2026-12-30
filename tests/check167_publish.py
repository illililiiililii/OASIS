"""Inject a producer policy change on the final DDR read. Offline ARM only."""
from hashlib import sha256
import json
from pathlib import Path
from struct import pack, unpack
from subprocess import check_output

from unicorn import UC_HOOK_MEM_READ
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC
from check96_dsp import (SOURCE, STATE, MSG, END, INPUT, OUTPUT, BYTES, SIZE, uyvy, compile_probe)

ROOT = Path(__file__).resolve().parents[1]
PATH = 'src/dsp/oasis_uyvy_publish.h'
BASE = '880a4491'
PATTERN = 0x12345678


def exercise(header, fixed):
    # Keep conversion, ABI, compiler and all memory locations identical.
    source = SOURCE.replace('#include "../../dsp/oasis_i420_band.h"',
                            header + '\n#include "../../dsp/oasis_i420_band.h"')
    cpu, entry = compile_probe(source, flags=('-std=c99',))
    cpu.mem_map(MSG, 4096)
    for addr in (INPUT, OUTPUT):
        cpu.mem_map(addr-128, 0x100000)
    raw = bytes(range(256)) * (SIZE//256)
    reference = uyvy(raw)
    pad = b'\xaf'*128
    cpu.mem_write(INPUT-128, pad+raw+pad)

    def put(addr, n):
        cpu.mem_write(addr, pack('<I', n))

    def word(addr):
        return unpack('<I', cpu.mem_read(addr, 4))[0]

    def invoke(state):
        cpu.mem_write(MSG, pack('<6I', state, INPUT, SIZE, OUTPUT, BYTES, PATTERN))
        cpu.reg_write(UC_ARM_REG_SP, 0x2e000)
        cpu.reg_write(UC_ARM_REG_LR, END)
        cpu.emu_start(entry, END, count=30_000_000)
        assert cpu.reg_read(UC_ARM_REG_PC) == END
        return cpu.reg_read(UC_ARM_REG_R0)

    assert not invoke(0)
    cfg, mar, probe, busy = unpack('<4I', cpu.mem_read(MSG+32, 16))
    assert len({cfg,mar,probe,busy}) == 4 and all(0x10000<=a<END for a in (cfg,mar,probe,busy))

    def inject(c, access, address, size, value, user):
        assert address == probe and size == 4
        reads.append(word(MSG+512))
        if len(reads)==2:
            assert reads==[0,3] and word(state)==1
            if address_to_change:
                put(address_to_change, late)

    cpu.hook_add(UC_HOOK_MEM_READ, inject, begin=probe, end=probe)
    result = {}
    for i, (name,address_to_change,late) in enumerate((
            ('clean',0,0), ('policy',cfg,0), ('cached',mar,1), ('busy',busy,1),
            ('pattern',probe,0))):
        # Each failure has its own producer. Never clear a quarantined state.
        state = STATE+16*i
        reads = []
        original = word(address_to_change) if address_to_change else 0
        cpu.mem_write(MSG+512, bytes(40))
        cpu.mem_write(OUTPUT-128, pad+bytes(BYTES)+pad)
        success = invoke(state)
        assert reads == [0,3] and word(MSG+512)==3
        assert cpu.mem_read(OUTPUT-128,BYTES+256)==pad+reference+pad
        assert cpu.mem_read(INPUT-128,SIZE+256)==pad+raw+pad
        for b in range(3):
            assert unpack('<3I',cpu.mem_read(MSG+516+b*12,12))==(OUTPUT+256000*b,256000,1)
        expected = int(name=='clean' or (not fixed and name!='pattern'))
        assert success==expected and word(state)==1-success, (fixed,name,success)
        if address_to_change:
            put(address_to_change,original)
        if not success:
            assert not invoke(state) and word(state)==1 and reads==[0,3] and word(MSG+512)==3
        result[name] = success
    return result


def run():
    if not __debug__:
        raise ValueError('checks required')
    old = check_output(['git','show',BASE+':'+PATH],cwd=ROOT).decode()
    updated = (ROOT/PATH).read_text(encoding='utf-8')
    return dict(physical=False,hardware_timing=False,compiler='GNU ARM reference',base=BASE,
                source=sha256(updated.encode()).hexdigest(),before=exercise(old,False),
                after=exercise(updated,True),cache_calls=3,bytes_per_frame=BYTES)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
