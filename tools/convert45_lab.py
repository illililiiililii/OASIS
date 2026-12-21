"""Isolated PC-only conversion comparison. No media or runtime modification."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from build_gates43 import build,WORK


def prepare(label):
    if not label.isalnum():raise ValueError('fresh ID')
    bundle=WORK/'astra45'/label
    folder=bundle/'USB/OASIS43'
    folder.mkdir(parents=True)
    build('sw_decode_bench',folder,bench44=True,compare45=True)
    files={'oasis43/'+p.name:dict(bytes=p.stat().st_size,sha256=sha256(p.read_bytes()).hexdigest())
           for p in sorted(folder.iterdir())}
    manifest=bundle/'manifest.json'
    manifest.write_text(json.dumps(dict(files=files),indent=2)+'\n')
    print(sha256(manifest.read_bytes()).hexdigest())


if __name__=='__main__':
    if not __debug__:raise ValueError()
    if len(sys.argv)==2:prepare(sys.argv[1])
    else:
        from gates43_guest import main
        raise SystemExit(main(compare45=True))
