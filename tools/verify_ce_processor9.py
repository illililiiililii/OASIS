"""Replay .061 processor-feature dispatch fragments offline with synthetic data pages."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
from unicorn import Uc, UC_HOOK_CODE, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import (UC_ARM_REG_R0, UC_ARM_REG_R3, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R4, UC_ARM_REG_D0,
                               UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_PC,
                               UC_CPU_ARM_CORTEX_A8)
from verify_av8 import inspect_rom, module_details, read_members

NEON = 0x8000001b


def check(folder, *, classifier=None):
    streams = read_members((folder/'BSP.hdr').read_bytes(), (folder/'BSP.spd.000').read_bytes())
    image, = (raw for _, _, raw, entry, _ in streams if entry['name'] == 'kernel')
    assert sha256(image).hexdigest() == '272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e'
    rom, read = inspect_rom(image, include_reader=True)
    cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
    cpu.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_A8)
    cpu.mem_map(0x84000000,0x60000)
    cpu.mem_map(0x40010000,0x90000)
    cpu.mem_map(0x85500000,0x20000)
    cpu.mem_map(0x20000000,0x10000)

    def span(va, n):
        try:
            return read(va,n)[0]
        except ValueError:
            if n <= 1:
                raise
            return span(va,n//2) + span(va+n//2,n-n//2)

    def word(address):
        return int.from_bytes(cpu.mem_read(address,4),'little')

    def put(address, value):
        cpu.mem_write(address,struct.pack('<I',value))

    def run(start,end):
        cpu.emu_start(start,end,count=1000)
        assert cpu.reg_read(UC_ARM_REG_PC) == end

    for name in ('nk.exe','kernel.dll','coredll.dll'):
        record = next(r for r in rom['contents'] if r['name'].lower()==name)
        mod = module_details(record,read)
        section = mod['sections'][0]
        cpu.mem_write(int(section['runtime_va'],16),span(int(section['stored_va'],16),section['size']))
    exp, = (e for e in mod['exports'] if e['name']=='IsProcessorFeaturePresent')
    stub = int(mod['virtual_base'],16)+int(exp['rva'],16)
    assert exp['ordinal']==1758 and stub==0x40026c0c
    sp = 0x2000f000
    cpu.reg_write(UC_ARM_REG_SP,sp)
    # Stop before BX and pass the destination as saved prefetch-abort LR.
    run(stub,stub+12)
    trap = cpu.reg_read(UC_ARM_REG_R3)
    assert trap==0xf101fef0
    cpu.reg_write(UC_ARM_REG_LR,trap+4)
    run(0x840223ec,0x84022408)
    syscall = cpu.reg_read(UC_ARM_REG_R3)
    assert syscall == 0xffffffbc
    # Only the API table setup and selector. The full privilege transition,
    # process marshalling and kernel startup are not being emulated here.
    run(0x8403c8a0,0x8403c8b8)
    table = word(0x85516e80)
    assert table == 0x8401e468 and word(table) == 0x32336e57
    cpu.reg_write(UC_ARM_REG_R7,syscall)
    run(0x8403d70c,0x8403d798)
    method = cpu.reg_read(UC_ARM_REG_R7)
    assert cpu.reg_read(UC_ARM_REG_R6)==0 and method==68
    targets = [word(word(table+slot)+4*method) for slot in (8,12)]
    assert targets==[0x8403ec88]*2
    # Alias the two global pointers to a private block and run the OEM setup
    # that fills callback +0xc0. No live ROM or guest memory is modified.
    oem = 0x20001000
    put(0x8550621c,oem)
    put(0x855176f8,oem)
    run(0x8400ca70,0x8400cab4)
    callback = word(oem+0xc0)
    assert callback==0x84013200 and word(0x840132cc)==0x84004ed0
    features = dict(struct.iter_unpack('<II',cpu.mem_read(0x84004ed0,80)))
    assert len(features)==10 and NEON not in features
    end = 0x2000e000

    def feature(code):
        cpu.reg_write(UC_ARM_REG_R0,code)
        cpu.reg_write(UC_ARM_REG_LR,end)
        cpu.reg_write(UC_ARM_REG_SP,sp)
        run(targets[0],end)
        assert cpu.reg_read(UC_ARM_REG_SP)==sp
        return cpu.reg_read(UC_ARM_REG_R0)

    observed = []
    def after_id(cpu,*_):
        observed.append(cpu.reg_read(UC_ARM_REG_R0))
    cpu.hook_add(UC_HOOK_CODE,after_id,begin=0x84013214,end=0x84013214)
    assert feature(NEON)==0 and len(observed)==1
    assert feature(0x80000001)==1 and len(observed)==1
    # The separate 0x1c path tests architecture version and does not by
    # itself establish any NEON context-switch support.
    put(0x85517704,0x20002000)
    for arch in (6,7):
        put(0x200022a0,arch)
        assert feature(0x8000001c)==int(arch>=7)
    for code in (0x80000004,0x80000017,0x80000018,NEON):
        assert feature(code)==int(bool(features.get(code,0) & 0x100))
    assert len(observed)==5
    # Offline original VFP setup and two-owner context transfer fragments.
    # The feature result is never overridden. No NEON instruction is run.
    cpu.reg_write(UC_ARM_REG_R0,oem)
    cpu.reg_write(UC_ARM_REG_LR,end)
    run(0x84017e40,end)
    callbacks = [word(oem+slot) for slot in (0x120,0x124)]
    assert callbacks == [0x84017e38,0x84017e3c] and all(word(a)==0xe12fff1e for a in callbacks)
    prev, new = 0x20004000,0x20006000
    put(0x20002000+0xb4,prev)
    put(0x20002000+0x94,new)
    if classifier:
        from unicorn.arm_const import UC_ARM_REG_FPSCR
        cpu.reg_write(UC_ARM_REG_FPSCR,0x400000)
        put(new+0xa4,0x800000)
    for i in range(32):
        cpu.reg_write(UC_ARM_REG_D0+i,0x101000+i)
        if i<16:
            put(new+0xac+8*i,0x202000+i)
    cpu.reg_write(UC_ARM_REG_R4,0x85517704)
    run(0x8401fb18,0x8401fb54)
    assert word(0x20002000+0xb4)==new
    assert all(word(prev+0xac+8*i)==0x101000+i for i in range(16))
    assert all(cpu.reg_read(UC_ARM_REG_D0+i)==0x202000+i for i in range(16))
    assert all(cpu.reg_read(UC_ARM_REG_D0+i)==0x101000+i for i in range(16,32))
    if classifier:
        assert word(prev+0xa4)==0x400000 and cpu.reg_read(UC_ARM_REG_FPSCR)==0x800000
        # Standalone ROM fragment with synthetic data. Opcode values are
        # arguments, never executed by this kernel fragment.
        ptr=word(0x8401faf4)
        assert ptr==0x85515000
        for enabled in (0,1):
            put(ptr,enabled)
            for opcode in classifier:
                cpu.reg_write(UC_ARM_REG_R0,opcode)
                cpu.reg_write(UC_ARM_REG_LR,end)
                run(0x8401fabc,end)
                result=cpu.reg_read(UC_ARM_REG_R0)
                assert result==int(enabled and ((opcode>>8)&15) in (10,11))
                if enabled:classifier[opcode]=result
    return dict(saved_d=16,upper_d_unchanged=16,stub=hex(stub),trap=hex(trap),method=method,kernel=hex(targets[0]),
                callback=hex(callback),emulated_midr=hex(observed[0]),
                oem_ids={hex(k):hex(v) for k,v in features.items()},neon=0)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    if not __debug__:
        parser.error('Enable assertions')
    print(json.dumps(check(parser.parse_args().folder)))
