"""OASIS read-only independent TI CE map overlap check (half-open intervals)."""
import argparse,hashlib,json,re,tarfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--ce',type=Path,required=True);a=p.parse_args()
h=hashlib.sha256(a.ce.read_bytes()).hexdigest();assert h=='4198607eefdd57a7a83beb64a65ac4a35d114ddb8caa073ca8a7ce1a054acc67'
with tarfile.open(a.ce) as arc:
 def read(suffix):
  files=[x for x in arc.getmembers() if x.isfile() and x.name.endswith(suffix)];assert len(files)==1
  return arc.extractfile(files[0]).read().decode('latin1')
 reg=read('/cetools/packages/ti/sdo/winceutils/cmem/drivers/cmem.reg')
 section=reg.split('IF _TGTPLAT = TI_EVM_3530',1)[1].split('ENDIF',1)[0]
 points={k:int(v,16) for k,v in re.findall(r'"Physical(Start|End)0"=dword:([0-9a-fA-F]+)',section)}
 tab=read('/examples/ti/sdo/ce/examples/servers/all_codecs/package/info/bin/ti_platforms_evm3530/all_x64P_memtab.c')
 rows={m.group(1):(int(m.group(3),16),int(m.group(3),16)+int(m.group(4),16)) for m in re.finditer(r'\{"([A-Z0-9_]+)",\s*(0x[0-9a-fA-F]+),\s*(0x[0-9a-fA-F]+),\s*(0x[0-9a-fA-F]+)',tab)}
 rows={k:rows[k] for k in ('DDRALGHEAP','DDR2','DSPLINKMEM','RESET_VECTOR')};rows['CMEM']=(points['Start'],points['End'])
os=(0x84800000,0x8fc00000)
clipped=sorted((max(start,os[0]),min(end,os[1])) for start,end in rows.values() if max(start,os[0])<min(end,os[1]))
merged=[]
for start,end in clipped:
 if merged and start<=merged[-1][1]:merged[-1]=(merged[-1][0],max(end,merged[-1][1]))
 else:merged.append((start,end))
size=sum(b-a for a,b in merged)
assert size==47*1024*1024+4096 and merged==[(0x85000000,0x87f01000)]
print(json.dumps({'ce_sha256':h,'stock_os_physical_assumption':[hex(x) for x in os], 'ce_example_regions':{k:[hex(x) for x in v] for k,v in rows.items()},'union_overlap':[list(map(hex,x)) for x in merged],'overlap_bytes':size,'note':'CMEM PhysicalEnd treated as exclusive as in existing analysis; source definition must be checked before relying on endpoint'},indent=2))
