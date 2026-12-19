"""OASIS .061 stock C64x+ packet, global and ring wait fragments only.

Isolated CPU with a private 64 KiB scratch array. The register file echoes
the written busy value forever. Never supplies a completion, never runs an
AU, real MMIO, or real memory. Independent fragment entries, not a trace.
Run from Repo with PYTHONPATH=tools.
"""
from oasis_stock_core import C, P, Q, U, Bus, Read, Write, BASE, SIZE, image, bind
from pathlib import Path
import hashlib
import struct

DLL = Path('../Workspace/astra35/read36f/libc6x.dll')
BRIDGE = Path('D:/gd13my-h264-neon/build/ti-codec-static/rom/dsp_bridge.dll')
OP = 0x83f01bb8
WAIT = 0x01845004
EXIT = 0x83c00000
HALF=0x83d94fbc
RING=0x83d9b470

def run(start):
    lib=bind(DLL)
    lib.c6x_set_reg.argtypes = (P,U,U)
    lib.c6x_set_reg.restype = None
    ram=image(BRIDGE)
    backing=(C.c_uint8*SIZE).from_buffer(ram)
    reads, writes=[],[]
    def rd(_,a,n):
        reads.append((lib.get_exec_pc(core),a,n))
        return regs.get(a,0)
    def wr(_,a,v,n):
        writes.append((lib.get_exec_pc(core),a,v,n))
        regs[a]=v
    regs={}
    # Synthetic B15, B3 and row pointers. A4 starts at 0 for both
    # global call sites so that the firmware itself must request wait.
    bus=Bus(None,Read(rd),Write(wr))
    core=lib.new(C.byref(bus))
    if not core: raise MemoryError
    try:
        lib.set_isa(core,2)
        lib.map_ram(core,BASE,SIZE,backing)
        queue=(C.c_uint8*0x10000)()
        pa=0x80100000
        lib.map_ram(core,pa,len(queue),queue)
        sp=0x83d76928
        struct.pack_into('<I',ram,sp+4-BASE,pa)
        struct.pack_into('<I',ram,sp+16-BASE,EXIT)
        lib.reset(core,start)
        for i,v in ((4,321 if start==HALF else 0),(35,EXIT),(47,sp),(20,pa),(56,pa+1600),(5,123),(36,456),(37,789)):
            lib.c6x_set_reg(core,i,v)
        ticks=Q()
        for _ in range(1024):
            pc=lib.get_pc(core)
            if pc==EXIT or (start==HALF and pc!=start): break
            if lib.step(core,1,C.byref(ticks)):raise ValueError(hex(pc))
        state=struct.unpack_from('<2I',ram,OP-BASE)
        if start==HALF:
            assert pc==0x83d94fc8 and not reads and not writes
            expected=bytearray(len(queue))
            struct.pack_into('<II',expected,24,321,123)
            struct.pack_into('<II',expected,1624,456,789)
            assert bytes(queue)==expected
            print(hex(start),'two STDW, four words in one packet, rows separated by 1600')
            return
        assert pc!=EXIT and len(reads)>100
        if start==RING:
            assert state==(14,1) and struct.unpack_from('<I',queue,84)==(1,)
            assert writes==[(0x83d9b874,0x1844010,pa+84,4),(0x83d9b894,0x1844014,1,4)]
            poll=(0x83d9bc68,0x83d9bc80,0x83d9bc98)
            target=0x1844014
        else:
            assert state==(13,3) and not any(queue)
            assert writes==[(0x83d9b940,WAIT,1,4)]
            poll=(0x83d9bcb0,0x83d9bcc8,0x83d9bce0)
            target=WAIT
        assert [r[0] for r in reads]==[*poll[:2]]+[poll[2]]*(len(reads)-2)
        assert all(r[1:]==(target,4) for r in reads)
        print(hex(start),'op',state,'still busy',hex(target),len(reads),'polls')
    finally:
        lib.free(core)


if __name__=='__main__':
    if not __debug__ or hashlib.sha256(DLL.read_bytes()).hexdigest()!=(
            '8ebd51c93f7fb70f794f7d65c1791ba523a9e03b636ac6730a299bbd58de3a5c'):
        raise ValueError('require pinned core and assertions')
    for entry in (HALF,0x83d9add8,0x83d9b1a4,RING):
        run(entry)
