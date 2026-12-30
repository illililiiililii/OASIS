"""Fresh local ARM artifacts. Keep the installed scalar DLL and sources unchanged."""
from hashlib import sha256
from pathlib import Path
from build_oasis50_fixed import build

WORK=Path(__file__).resolve().parents[2]/'Workspace'
DIR=WORK/'astra92'/'mdct172'
BASE=WORK/'astra84/sat84/i30lc50.dll'
PIN='05aeb401263fac2bb639cd1502ceccf2bcc1b2fc199de7b12d9c18396f0365c9'

if __name__=='__main__':
    if not __debug__ or sha256(BASE.read_bytes()).hexdigest()!=PIN:
        raise ValueError('stock PC84 pin mismatch')
    DIR.mkdir()
    for name in ('baseline.elf','rotations.elf','i30lc50.dll'):
        out=DIR/name
        build(WORK/'accel9-ce/ffmpeg-7.1.1',out,WORK/'astra50/lc.elf',
              pack79=True,clip79=True,unroll81=True,cpu82='cortex-a8',sat84=True,
              rotations172=name!='baseline.elf')
        print(name,out.stat().st_size,sha256(out.read_bytes()).hexdigest(),flush=True)
