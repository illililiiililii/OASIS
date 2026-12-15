"""Check the stock reset branch and five delay packets; not a DSP emulator."""
import argparse,hashlib,json,struct,subprocess,tempfile
from pathlib import Path
import pefile
p=argparse.ArgumentParser();p.add_argument('--bridge',type=Path,required=True);p.add_argument('--dis',type=Path,required=True);a=p.parse_args()
b=a.bridge.read_bytes(); assert hashlib.sha256(b).hexdigest()=='4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'
pe=pefile.PE(data=b,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase
dst,n,src=struct.unpack('<III',pe.get_data(0x10254410-base,12));assert (dst,n,src)==(0x83c00000,512,0x10001238)
code=pe.get_data(src-base,n)
with tempfile.TemporaryDirectory() as t:
 f=Path(t)/'segment';f.write_bytes(code)
 listing=subprocess.check_output([str(a.dis),str(f),hex(dst),hex(dst),hex(dst+32)],text=True).splitlines()
expected=['83c00000 mvk .S2 6848,b0','83c00004 mvkh .S2 2213675008,b0','83c00008 b .S2 b0','83c0000c mvk .L2 0,b0','83c00010 mvc .S2 b0,ier','83c00014 nop 1','83c00018 nop 1','83c0001c nop 1']
assert listing==expected,listing
words=struct.unpack_from('<8I',code);assert words==(0x000d602a,0x0041f96a,0x00000362,0x0000a35a,0x020003a2,0,0,0)
assert all(not (x&1) for x in words)
target=(((words[1]>>7)&65535)<<16)|((words[0]>>7)&65535);assert target==0x83f21ac0
rows=[]
for slot in range(5):
 i=3+slot;rows.append({'slot':slot+1,'pc':hex(dst+i*4),'word':hex(words[i]),'gnu':listing[i]})
print(json.dumps({'scope':'static bounded trace using TI branch-delay rules, not independent DSP execution','branch':listing[2],'latched_branch_target':hex(target),'slot_1_b0_after':'0x0','slot_2_ier_write_value':'0x0','branch_target_depends_on_pre_slot_b0':True,'delay_slots':rows,'pc_after_five_slots':hex(target),'assumptions':['unconditional execution, no reset/fault, code mapped as table indicates','MVC control register timing and external interrupt behavior not simulated'],'bridge_sha256':hashlib.sha256(b).hexdigest(),'dis_sha256':hashlib.sha256(a.dis.read_bytes()).hexdigest()},indent=2))
