"""Offline CE6 classifier replay plus byte-lane model of a non-deployed ARM object."""
import os
from pathlib import Path
from random import Random
import re
from subprocess import run
from tempfile import TemporaryDirectory

from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM
from elftools.elf.elffile import ELFFile
from oasis29_explorer import OEM
from verify_ce_processor9 import check


def model(code):
    # No changes to feature gates or coprocessor access. Only model the
    # lane operations and load/store relationships present in the object.
    ops=list(Cs(CS_ARCH_ARM,CS_MODE_ARM).disasm(code,0))
    assert len(ops)*4==len(code)==60
    names=[i.mnemonic for i in ops]
    assert names==['vld1.8']*4+['vzip.8','vorr','vzip.8','vzip.8','ldr','ldr']+['vst1.8']*4+['bx']
    assert [i.op_str for i in ops[8:10]]==['r0, [sp]','r1, [sp, #4]'] and ops[-1].op_str=='lr'
    vector={}
    for i in ops:
        if i.mnemonic.startswith('v'):
            for prefix,idx in re.findall(r'\b([dq])(\d+)',i.op_str):
                assert int(idx)<(4 if prefix=='q' else 8)
            vector[int.from_bytes(i.bytes,'little')]=None
    rng=Random(47)
    for shift in range(16):
        ram=bytearray(rng.randbytes(8192))
        y=shift
        args=[y,y+833,2049+shift,2611+shift,4112+shift,4112+shift+1613]
        d=[None]*8
        def get(name):
            size=2 if name[0]=='q' else 1
            start=int(name[1:])*size
            return b''.join(d[start:start+size])
        def put(name,value):
            start=int(name[1:])*(len(value)//8)
            for j in range(len(value)//8):d[start+j]=value[j*8:j*8+8]
        before=bytes(ram)
        for x in range(0,800,16):
            reg=[addr+off for addr,off in zip(args,[x,x,x//2,x//2,x*2,x*2])]
            for i in ops[:-1]:
                op=i.op_str
                if i.mnemonic in ('vld1.8','vst1.8'):
                    ptr=int(re.search(r'\[r(\d)\]',op)[1])
                    start=reg[ptr]
                    for name in re.findall(r'd\d',op):
                        if i.mnemonic=='vld1.8':put(name,ram[start:start+8])
                        else:ram[start:start+8]=get(name)
                        start+=8
                    if op.endswith('!'):reg[ptr]=start
                elif i.mnemonic=='vzip.8':
                    a,b=op.split(', ')
                    zipped=bytes(k for pair in zip(get(a),get(b)) for k in pair)
                    n=len(zipped)//2
                    put(a,zipped[:n]);put(b,zipped[n:])
                elif i.mnemonic=='vorr':
                    a,b,c=op.split(', ')
                    assert b==c
                    put(a,get(b))
                else:
                    n=int(op[1])
                    reg[n]=reg[4+n]
        expected=bytearray(before)
        for row in range(2):
            for i in range(800):
                k=args[4+row]+2*i
                expected[k]=before[args[2+(i&1)]+i//2]
                expected[k+1]=before[args[row]+i]
        assert ram==expected
    return vector


if __name__=='__main__':
    if not __debug__:raise ValueError()
    with TemporaryDirectory() as tmp:
        obj=Path(tmp)/'pair.o'
        run([os.environ['GD13MY_HOME_CC'],'-c','tests/uyvy47.S','-o',obj],check=True)
        with obj.open('rb') as f:
            opcodes=model(ELFFile(f).get_section_by_name('.text').data())
    # Control VFP instructions plus representative F2/F3/F4 families.
    opcodes.update({0xed900a00:None,0xed900b00:None,0xf2020844:None})
    report=check(OEM/'GD13MY',classifier=opcodes)
    assert opcodes[0xed900a00]==opcodes[0xed900b00]==1
    # A two-D VLD/VST happens to encode 0xA. The one-D forms and
    # VZIP/VMOV do not. A context switch can precede any instruction.
    assert {k for k,v in opcodes.items() if v and k>>24>=0xf2}=={
        0xf4200a0f,0xf4214a0f,0xf4002a0d,0xf4000a0f,0xf4016a0d,0xf4014a0f}
    assert not opcodes[0xf422270f] and not opcodes[0xf3b22183] and not opcodes[0xf2226152]
    print(report)
    print({hex(k):v for k,v in opcodes.items()})
