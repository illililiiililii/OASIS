"""Extract hash-pinned target segment and report load-table containment only."""
import argparse,hashlib,json,struct
from pathlib import Path
import pefile
p=argparse.ArgumentParser();p.add_argument('--bridge',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
b=a.bridge.read_bytes();assert hashlib.sha256(b).hexdigest()=='4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'
pe=pefile.PE(data=b);base=pe.OPTIONAL_HEADER.ImageBase
rows=list(struct.iter_unpack('<III',pe.get_data(0x10254410-base,51*12)));assert rows[-1]==(0,0,0);rows=rows[:-1]
target=[(d,n,s) for d,n,s in rows if d<=0x83f21ac0<d+n];assert target==[(0x83f21860,0x440,0x102539d8)]
d,n,s=target[0];data=pe.get_data(s-base,n);h=hashlib.sha256(data).hexdigest();assert h=='f46e09c1c30f236437c69fae6980a7260a06a73fbed2f390e7eb5f6c7c0388cc';a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_bytes(data)
print(json.dumps({'sha256':h,'segment':{'start':hex(d),'end_exclusive':hex(d+n),'source_va':hex(s)},'load_table_only':{hex(addr):[{'start':hex(x),'end_exclusive':hex(x+size)} for x,size,_ in rows if x<=addr<x+size] for addr in (0x83f21ac0,0x83d76928,0x83eff840)},'limitation':'load record containment does not establish physical RAM, reservations, mapping, or valid stack use'},indent=2))
