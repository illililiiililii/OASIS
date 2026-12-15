"""Make isolated 512-byte stock/reset and two mutated negative-control inputs."""
import argparse, hashlib
from pathlib import Path
import pefile
p=argparse.ArgumentParser();p.add_argument('--bridge',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
b=a.bridge.read_bytes();assert hashlib.sha256(b).hexdigest()=='4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae'
pe=pefile.PE(data=b);raw=bytearray(pe.get_data(0x1238,512));assert raw[:12].hex()=='2a600d006af9410062030000'
a.out.mkdir(parents=True,exist_ok=True);(a.out/'stock-reset.bin').write_bytes(raw)
conditional=raw.copy();conditional[3]=0x20;(a.out/'control-predicate.bin').write_bytes(conditional)
nop=raw.copy();nop[:4]=bytes(4);(a.out/'control-nop.bin').write_bytes(nop)
