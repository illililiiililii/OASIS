"""Scan symbol-bounded ARM ELF functions for high VFP/NEON operands."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM
from elftools.elf.elffile import ELFFile


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('elf',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    blob=a.elf.read_bytes();rows=[];skipped=[]
    with a.elf.open('rb') as f:
        elf=ELFFile(f);symtab=elf.get_section_by_name('.symtab');cs=Cs(CS_ARCH_ARM,CS_MODE_ARM)
        for s in symtab.iter_symbols():
            if s['st_info']['type']!='STT_FUNC' or not s['st_size'] or not isinstance(s['st_shndx'],int):continue
            va,size=s['st_value'],s['st_size']
            if va&1:skipped.append(s.name);continue
            sec=elf.get_section(s['st_shndx']);off=va-sec['sh_addr'];data=sec.data()[off:off+size]
            if off<0 or len(data)!=size:skipped.append(s.name);continue
            high=[];vector=0
            for i in cs.disasm(data,va):
                if not i.mnemonic.startswith('v'):continue
                vector+=1
                regs=[f'{kind.lower()}{num}' for kind,num in re.findall(r'\b([dq])(\d+)\b',i.op_str,re.I)
                      if (kind.lower()=='d' and int(num)>=16) or (kind.lower()=='q' and int(num)>=8)]
                if regs:high.append(dict(va=hex(i.address),mnemonic=i.mnemonic,operands=i.op_str))
            if vector:rows.append(dict(name=s.name,address=hex(va),size=size,vector_instructions=vector,
                                       upper_hits=len(high),samples=high[:3]))
    with a.output.open('x',encoding='utf-8') as f:
        json.dump({'elf_sha256':sha256(blob).hexdigest(),'functions':rows,'thumb_or_invalid_skipped':skipped,
                   'scope':'symbol-sized ARM bodies; no dynamic reachability, indirect dependencies or safety proof'},f,indent=2);f.write('\n')


if __name__=='__main__':main()
