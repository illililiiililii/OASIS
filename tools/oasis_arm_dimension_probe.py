"""OASIS independent stock videodev ARM query boundary; no hardware access."""
import argparse,hashlib,json,struct
from pathlib import Path
import pefile
from unicorn import Uc,UC_ARCH_ARM,UC_MODE_ARM,UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0,UC_ARM_REG_PC,UC_ARM_REG_LR,UC_ARM_REG_SP
p=argparse.ArgumentParser();p.add_argument('--rom',type=Path,required=True);a=p.parse_args()
raw=(a.rom/'videodev.dll').read_bytes();h=hashlib.sha256(raw).hexdigest()
assert h=='8ea6bc31284d8225680ff0dad537e037df2126f7bdf05de490739c7771787ebf'
base,obj,req,stop,sp=0x10000000,0x20000000,0x20001000,0x20002000,0x2000f000
image=pefile.PE(data=raw).get_memory_mapped_image()
c=Uc(UC_ARCH_ARM,UC_MODE_ARM);c.mem_map(base,(len(image)+4095)&~4095);c.mem_write(base,image);c.mem_map(obj,0x10000)
def logs(cpu,pc,size,user): cpu.reg_write(UC_ARM_REG_PC,cpu.reg_read(UC_ARM_REG_LR))
c.hook_add(UC_HOOK_CODE,logs,begin=base+0xe084,end=base+0xe084)
rows=[]
for w,hgt in [(800,479),(800,480),(800,481),(816,480),(0,480),(65536,65536)]:
 c.mem_write(obj,bytes(0x700));c.mem_write(req,struct.pack('<8I',6,0,w,hgt,0,320,240,640));c.mem_write(req+0x74,struct.pack('<I',3))
 for reg,val in ((UC_ARM_REG_R0,obj),(UC_ARM_REG_R0+1,req),(UC_ARM_REG_R0+2,1),(UC_ARM_REG_SP,sp),(UC_ARM_REG_LR,stop)): c.reg_write(reg,val)
 c.emu_start(base+0x858c,stop,count=3000); assert c.reg_read(UC_ARM_REG_PC)==stop
 value=struct.unpack('<I',c.mem_read(obj+0x44,4))[0]
 rows.append({'w':w,'h':hgt,'product_math':w*hgt,'product_arm32':(w*hgt)&0xffffffff,'query_44':value})
assert [row['query_44'] for row in rows]==[5,5,3,3,5,5]
print(json.dumps({'rom_sha256':h,'scope':'isolated query branch; no full IOCTL, allocation, codec or hardware','cases':rows},indent=2))
