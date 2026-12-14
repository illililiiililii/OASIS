"""Interpret a bounded .061 C64x+ descriptor-filter block. No DSP or device I/O."""
from hashlib import sha256
from pathlib import Path
import argparse
import re
from verify_gd13my_dsp7 import disassemble, payload, words

START, END = 0x83f09900, 0x83f09d40
UNUSED = 0xdeadbead


def parse(root, dis):
    data = (root/'dsp_bridge.dll').read_bytes()
    assert sha256(data).hexdigest()=='4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'
    assert sha256(dis.read_bytes()).hexdigest()=='0c13e892c1206d068dd2bf0105a63b54fba192675fbd95e58a21737e13a10272'
    seg = payload(data)
    assert words(seg,0x83ed6bd0,7)==(0x83e28da0,0,0x83e2c700,0x83e2c5e0,0x83e2c6a0,0,0x83e2c780)
    lines = disassemble(dis,seg[0x83f07fa0],0x83f07fa0,START,END)
    packets = {}
    for index,line in enumerate(lines):
        addr,instruction=line.split(' ',1)
        assert int(addr,16)==START+index*4
        if not instruction.startswith('|| '):
            packet = []
            packets[int(addr,16)] = packet
        fields = instruction.removeprefix('|| ').split()
        pred = fields.pop(0) if fields[0].startswith('[') else None
        packet.append((pred,fields[0],fields[-1].split(',')))
    assert START+len(lines)*4==END
    return packets


def run(packets, records, body):
    sp, request, reply = 0x1000, 0x2000, 0x3000
    mem = {sp+4:request,sp+8:reply}
    for i,n in enumerate(body):
        mem[request+4*i] = n
    for i in range(25):
        row = records[i] if i<len(records) else (0,0,UNUSED)
        for j,n in enumerate(row):
            mem[sp+16+i*20+j*4] = n
    regs = {'b15':sp}
    tick,pc = 0,START
    pending = {}
    branch = None

    def arg(s):
        return regs[s] if s[0] in 'ab' else int(s)

    def addr(s):
        term = re.fullmatch(r'\*\+([ab]\d+)\((\d+)\)',s)
        assert term
        return regs[term[1]]+int(term[2])

    while pc!=END:
        assert tick<20000
        for t in sorted(k for k in pending if k<=tick):
            regs.update(pending.pop(t))
        duration = 1
        jump,branch = branch,None
        for pred,op,operands in packets[pc]:
            if pred:
                assert pred in ('[b0]','[!b0]') and op=='bnop'
                if bool(regs['b0']) != (pred=='[b0]'):
                    continue
            first,last = operands[0],operands[-1]
            delay = 1
            if op=='bnop':
                assert len(packets[pc])==1 and last in ('4','5')
                duration = int(last)+1
                if last=='4':
                    branch = int(first,16)
                else:
                    jump = int(first,16)
                continue
            if op=='nop':
                duration = int(first)
                continue
            if op=='stw':
                p = addr(last)
                assert p in (sp+548,sp+552) or reply<=p<reply+216
                mem[p] = arg(first)
                continue
            if op=='ldw':
                result = mem[addr(first)]
                delay = 5
            elif op=='mvk':
                result = arg(first)
            elif op=='mvkh':
                result = (arg(last)&65535)|arg(first)
            elif op=='set':
                assert operands[1:3]==['4','15']
                result = arg(first)|0xfff0
            else:
                a,b = map(arg,operands[:2])
                if op=='mpy32':
                    result,delay = a*b,4
                elif op=='shl':
                    result = a<<b
                else:
                    result = {'cmpltu':int(a<b),'cmpgtu':int(a>b),'cmpeq':int(a==b),
                              'add':a+b,'addaw':a+4*b,'or':a|b,'and':a&b}[op]
            updates = pending.setdefault(tick+delay,{})
            assert last not in updates
            updates[last] = result&0xffffffff
        tick += duration
        pc = jump if jump else pc+4*len(packets[pc])
    return [tuple(mem[reply+20+20*i+4*j] for j in range(5)) for i in range(mem[reply+12])]


def verify(root,dis):
    packets = parse(root,dis)
    fixed = (1,47104,4,0,0)
    rows = [(512,4,17),(4096,16,2),(3072,16,2),(4411296,16,17)]
    prefix = [(1,512,4,0,0),(1,4411296,16,0,0)]
    for slot in (1,2,3):
        for w,h in ((800,480),(720,480),(641,359)):
            body = [6,2,slot,800,480,w,h,w,h]
            expected = list(prefix)
            if slot==1 and (w,h)!=(800,480):
                expected.append((1,2*((w+15)&~15)*((h+15)&~15),1024,0,0))
            expected.append(fixed)
            result = run(packets,rows,body)
            assert result==expected,(result,expected)
            print('body+8',slot,w,h,result)
    for stop in ((2,4,UNUSED),(0,4,17)):
        assert run(packets,[rows[0],stop,rows[3]],body)==[prefix[0],fixed]
    assert run(packets,[(0,16,2)]*25,body)==[fixed]
    print('12 descriptor cases')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('dis',type=Path)
    if not __debug__:
        p.error('Requires assertions')
    args=p.parse_args()
    verify(args.root,args.dis)
