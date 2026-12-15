"""OASIS: inspect the hash-pinned stock DSP load table; no instruction execution."""
import argparse,hashlib,json,struct,subprocess,tempfile
from pathlib import Path
import pefile
p=argparse.ArgumentParser();p.add_argument('--bridge',type=Path,required=True);p.add_argument('--dis',type=Path,required=True);a=p.parse_args()
b=a.bridge.read_bytes();h=hashlib.sha256(b).hexdigest();assert h=='4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'
pe=pefile.PE(data=b,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase
rows=list(struct.iter_unpack('<III',pe.get_data(0x10254410-base,51*12)));assert rows[-1]==(0,0,0)
parts=[]
for dst,n,src in rows[:-1]:
 raw=pe.get_data(src-base,n);assert len(raw)==n and 0x83c00000<=dst<dst+n<=0x84000000
 parts.append((dst,n,src,raw))
ordered=sorted(parts);overlaps=[(hex(x[0]),hex(y[0])) for x,y in zip(ordered,ordered[1:]) if x[0]+x[1]>y[0]]
listing={}
for target in (0x83c00000,0x83f21ac0,0x83d99264):
 selected=[(d,n,s,raw) for d,n,s,raw in parts if d<=target<d+n];assert len(selected)==1
 dst,n,src,raw=selected[0]
 with tempfile.TemporaryDirectory() as temp:
  f=Path(temp)/'segment';f.write_bytes(raw)
  lines=subprocess.check_output([str(a.dis),str(f),hex(dst),hex(target),hex(target+32)],text=True).splitlines()
 listing[hex(target)]={'segment_base':hex(dst),'segment_length':n,'instructions':lines}
print(json.dumps({'bridge_sha256':h,'segments':len(parts),'total_payload_bytes':sum(x[1] for x in parts),'first_record':{'destination':hex(parts[0][0]),'length':parts[0][1],'source_va':hex(parts[0][2])},'overlap_pairs':overlaps,'disassembler_sha256':hashlib.sha256(a.dis.read_bytes()).hexdigest(),'disassembly_not_execution':listing},indent=2))
