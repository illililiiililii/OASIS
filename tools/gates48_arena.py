"""Private PC guest only. No external medium, installer, certification or display."""
import json
import re
import shutil
import sys
from build_gates43 import WORK,build
from gates43_guest import main,file_hash

def verify(folder):
    log,=folder.glob('*.usb')
    data=log.read_text('ascii')
    assert data.startswith('OASIS43 arena48 NEW\nBEGIN arena48') and 'FAIL ' not in data
    assert data.count('cycle OK')==2 and 'END OK' in data
    frames=re.findall(r'frame=(\d+) step_ms=\d+ crc=([a-fA-F0-9]{8})',data)
    assert len(frames)==24 and frames[:12]==frames[12:]
    assert [int(n) for n,_ in frames]==list(range(12))*2
    for segment in data.split(' pass=')[1:]:
        values=dict((name,int(va)) for name,va in re.findall(r'(\w+) free=\d+ va=(\d+)',segment))
        assert values['loaded']-values['closed']==4*1024*1024
        assert values['released']==values['before']
    return data


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3 or not all(n.isalnum() for n in sys.argv[1:]):
        raise ValueError('fresh bundle and run IDs')
    root=WORK/'astra48'
    codec=root/'pressure/i30sf48.dll'
    pin='e864de269f7b881f045a3889091dcbe7d534ed09309957566d6559363db472f4'
    assert file_hash(codec)==pin
    bundle=root/sys.argv[1]
    folder=bundle/'USB/OASIS43'
    folder.mkdir(parents=True)
    result=build('arena48',folder)
    shutil.copyfile(codec,folder/codec.name)
    assert file_hash(folder/codec.name)==pin
    files={'oasis43/'+p.name:dict(bytes=p.stat().st_size,sha256=file_hash(p))
           for p in sorted(folder.iterdir())}
    assert len(files)==3
    manifest=bundle/'manifest.json'
    manifest.write_text(json.dumps(dict(files=files),indent=2)+'\n')
    folder_out=root/sys.argv[2]
    result=main(arena48=file_hash(manifest))
    if result:raise SystemExit(result)
    print(verify(folder_out))
