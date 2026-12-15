"""OASIS reproducible selected ARM disassembly of hash-pinned stock PE files."""
import argparse,hashlib,json
from pathlib import Path
import pefile
from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM
p=argparse.ArgumentParser();p.add_argument('--rom',type=Path,required=True);a=p.parse_args()
spans={'dsp_bridge.dll':[(0x25625c,0x256298),(0x2562f4,0x256358),(0x2576a0,0x2576f8)],'videodev.dll':[(0x87a8,0x87d8),(0xa694,0xa718)]}
expected={'videodev.dll':'8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf','dsp_bridge.dll':'4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'}
result={};md=Cs(CS_ARCH_ARM,CS_MODE_ARM)
for name,regions in spans.items():
 raw=(a.rom/name).read_bytes();h=hashlib.sha256(raw).hexdigest();assert h==expected[name]
 img=pefile.PE(data=raw).get_memory_mapped_image();result[name]={'sha256':h,'spans':[]}
 for start,end in regions:
  ins=list(md.disasm(img[start:end],0x10000000+start));assert len(ins)*4==end-start
  result[name]['spans'].append({'rva':[hex(start),hex(end)],'instructions':[f'{i.address:08x} {i.mnemonic} {i.op_str}' for i in ins]})
print(json.dumps(result,indent=2))
