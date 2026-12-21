"""Measure only the emulated .061 store. No AA, private material or USB package."""
import sys
import json
from build_gates43 import build,WORK
from gates43_guest import main

if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3 or not all(n.isalnum() for n in sys.argv[1:]):
        raise ValueError('fresh bundle and run IDs')
    bundle=WORK/'astra44'/sys.argv[1]
    folder=bundle/'USB/OASIS43'
    folder.mkdir(parents=True)
    result=build('ram44',folder)
    from hashlib import sha256
    files={'oasis43/'+p.name:dict(bytes=p.stat().st_size,sha256=sha256(p.read_bytes()).hexdigest())
           for p in sorted(folder.iterdir())}
    (bundle/'manifest.json').write_text(json.dumps(dict(files=files),indent=2)+'\n')
    raise SystemExit(main(ram44=True))
