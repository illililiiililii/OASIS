"""Inventory ARM PE .text vector registers and FFmpeg H.264 ARM assembly tokens."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import pefile
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM

REG=re.compile(r'\b([dq])(\d+)\b',re.I)


def scan_pe(path):
    raw=path.read_bytes()
    pe=pefile.PE(data=raw)
    cs=Cs(CS_ARCH_ARM,CS_MODE_ARM)
    cs.skipdata=True
    rows=[]
    for sec in pe.sections:
        if not sec.Characteristics & 0x20000000: continue
        for ins in cs.disasm(sec.get_data(),pe.OPTIONAL_HEADER.ImageBase+sec.VirtualAddress):
            regs=[(a.lower(),int(b)) for a,b in REG.findall(ins.op_str)]
            upper=[f'{kind}{n}' for kind,n in regs if (kind=='d' and n>=16) or (kind=='q' and n>=8)]
            if upper and ins.mnemonic.startswith('v'):
                rows.append(dict(va=hex(ins.address),mnemonic=ins.mnemonic,operands=ins.op_str,upper=upper))
    return dict(path=path.name,sha256=sha256(raw).hexdigest(),upper_operand_hits=len(rows),sample=rows[:80],
                caveat='linear ARM text scan includes literal data and omits Thumb/interprocedural proof')


def source_scan(root):
    rows=[]
    for path in sorted((root/'libavcodec/arm').glob('h264*neon.S')):
        text=path.read_text(encoding='utf-8')
        hits=[]
        for number,line in enumerate(text.splitlines(),1):
            code=line.split('@',1)[0]
            matches=[f'{k.lower()}{n}' for k,n in REG.findall(code)
                     if (k.lower()=='d' and int(n)>=16) or (k.lower()=='q' and int(n)>=8)]
            if matches: hits.append(dict(line=number,registers=matches,text=code.strip()))
        rows.append(dict(file=str(path.relative_to(root)).replace('\\','/'),sha256=sha256(path.read_bytes()).hexdigest(),
                         count=len(hits),examples=hits[:20]))
    return rows


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--neon-pe',type=Path,required=True)
    p.add_argument('--scalar-pe',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    with a.output.open('x',encoding='utf-8') as f:
        json.dump(dict(pe=[scan_pe(a.neon_pe),scan_pe(a.scalar_pe)],source=source_scan(a.source)),f,indent=2);f.write('\n')
