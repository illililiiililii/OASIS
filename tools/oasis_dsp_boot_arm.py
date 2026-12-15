"""Capture selected stock ARM DSP image-load and reset-related instructions."""
import argparse,hashlib,json
from pathlib import Path
import pefile
from capstone import Cs,CS_ARCH_ARM,CS_MODE_ARM
p=argparse.ArgumentParser();p.add_argument('--bridge',type=Path,required=True);a=p.parse_args()
b=a.bridge.read_bytes();h=hashlib.sha256(b).hexdigest();assert h=='4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'
img=pefile.PE(data=b).get_memory_mapped_image();cs=Cs(CS_ARCH_ARM,CS_MODE_ARM)
spans=[(0x257154,0x2571a8),(0x25736c,0x25739c),(0x2573a8,0x2573d0),(0x257470,0x2574b4),(0x257530,0x2575d8),(0x257730,0x25782c)]
result=[]
for lo,hi in spans:
 ins=list(cs.disasm(img[lo:hi],0x10000000+lo));assert len(ins)*4==hi-lo
 result.append({'rva_start':hex(lo),'rva_end_exclusive':hex(hi),'a32':[f'{x.address:08x} {x.mnemonic} {x.op_str}' for x in ins]})
print(json.dumps({'bridge_sha256':h,'scope':'static disassembly only; literal targets and actual MMIO actions require separate mapping','spans':result},indent=2))
