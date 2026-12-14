"""Copy only bounded numeric diagnostics and camera event metadata from completed runs."""
import argparse
import json
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('roots',nargs='+',type=Path)
p.add_argument('--output-dir',required=True,type=Path)
a=p.parse_args()
for root in a.roots:
    status=json.loads((root/'virtual-phone.json').read_bytes())
    if status.get('stop')!='guest_stopped':
        raise ValueError('Guest did not stop normally: '+str(root))
    for source,suffix in (('field-diagnostics.log','field.log'),('virtual-phone.av13.jsonl','rear.jsonl')):
        data=(root/source).read_bytes()
        with (a.output_dir/(root.name+'-'+suffix)).open('xb') as f:
            f.write(data)
