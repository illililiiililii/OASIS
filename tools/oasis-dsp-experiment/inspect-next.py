"""Disassemble two original stock DSP windows; no CPU execution."""
import argparse,hashlib,json,struct,subprocess,tempfile
from pathlib import Path
import pefile
p=argparse.ArgumentParser();p.add_argument('--bridge',type=Path,required=True);p.add_argument('--dis',type=Path,required=True);a=p.parse_args()
b=a.bridge.read_bytes();assert hashlib.sha256(b).hexdigest()=='4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae';pe=pefile.PE(data=b);base=pe.OPTIONAL_HEADER.ImageBase
rows=list(struct.iter_unpack('<III',pe.get_data(0x10254410-base,51*12)))[:-1];results=[]
for t in (0x83f21afc,0x83ef8dd4):
 (d,n,s),=[r for r in rows if r[0]<=t<r[0]+r[1]]
 with tempfile.TemporaryDirectory() as tmp:
  f=Path(tmp)/'segment';f.write_bytes(pe.get_data(s-base,n));lines=subprocess.check_output([str(a.dis),str(f),hex(d),hex(t),hex(t+40)],text=True).splitlines()
 results.append({'pc':hex(t),'segment_start':hex(d),'segment_end_exclusive':hex(d+n),'source_va':hex(s),'listing':lines})
print(json.dumps({'scope':'GNU disassembly, not execution; 01840000 device mapping not established','bridge_sha256':hashlib.sha256(b).hexdigest(),'dis_sha256':hashlib.sha256(a.dis.read_bytes()).hexdigest(),'windows':results},indent=2))
