"""Execute the first two single-instruction stock C64x+ packets; stop at unknown opcode.
This intentionally tiny independent model does not simulate pipeline, interrupts or DSP boot.
"""
import argparse, hashlib, json, struct, subprocess, tempfile
from pathlib import Path
import pefile
p=argparse.ArgumentParser();p.add_argument('--bridge',type=Path,required=True);p.add_argument('--dis',type=Path,required=True);a=p.parse_args()
raw=a.bridge.read_bytes(); h=hashlib.sha256(raw).hexdigest();assert h=='4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'
pe=pefile.PE(data=raw,fast_load=True); base=pe.OPTIONAL_HEADER.ImageBase
dst,n,src=struct.unpack('<III',pe.get_data(0x10254410-base,12)); assert (dst,n,src)==(0x83c00000,512,0x10001238)
code=pe.get_data(src-base,n)
with tempfile.TemporaryDirectory() as t:
 f=Path(t)/'stock'; f.write_bytes(code); listing=subprocess.check_output([str(a.dis),str(f),hex(dst),hex(dst),hex(dst+12)],text=True).splitlines()
assert listing[:3]==['83c00000 mvk .S2 6848,b0','83c00004 mvkh .S2 2213675008,b0','83c00008 b .S2 b0'],listing
b0=0xdeadbeef; pc=dst; trace=[]
for i in range(3):
 word=struct.unpack_from('<I',code,i*4)[0]; before=b0
 if word==0x000d602a:
  immediate=(word>>7)&0xffff; b0=immediate if immediate<0x8000 else immediate-0x10000; b0 &= 0xffffffff; operation='MVK sign-extend imm16 to B0'
 elif word==0x0041f96a:
  immediate=(word>>7)&0xffff; b0=(b0&0xffff)|(immediate<<16); operation='MVKH replace B0 high half'
 else:
  trace.append({'pc':hex(pc),'word':hex(word),'gnu':listing[i],'status':'unsupported: branch delay and control flow not implemented'});break
 assert not word&1
 trace.append({'pc':hex(pc),'word':hex(word),'gnu':listing[i],'operation':operation,'b0_before':hex(before),'b0_after':hex(b0),'next_pc':hex(pc+4),'status':'executed simplified ISA model'});pc+=4
assert b0==0x83f21ac0 and pc==0x83c00008
print(json.dumps({'bridge_sha256':h,'disassembler_sha256':hashlib.sha256(a.dis.read_bytes()).hexdigest(),'initial_b0':'0xdeadbeef','model':'exact opcode whitelist, isolated scalar single packets; not a DSP simulator and no hardware execution','trace':trace},indent=2))
