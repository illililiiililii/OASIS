"""OASIS virtual phone A/B, fixed Terra trace receiver and SDK, no physical USB."""
import json
import shutil
import sys
from hashlib import sha256
from pathlib import Path
import av13_virtual as av

USB='8485359c869c600d5e6365af854496f60945ec9a88a7e0691d73dedf3eacea13'
STRIP='ec5dd31f0672c60b74ef8547f13fa26f7c267cd67c22ff04349b679b8ae16421'
WORD='4af7b9cd3ad41b2f0878a8ac0f13834f89ea27d66cb078f72bce5fd98a057f18'
NAV='865a34644e6c6ce8ec8ed6daa4eec732e94261711b98c0d17dee45dd5d78ad63'
BASE='bbee8173ddccb2fd0e8605d35ca0f01d466c2e74b522decbcc68656bb847a28e'
APP='b07488068be50cf9042c58db2209b0523980893bb74a358301a0ac88da43ff65'
SUFFIX='isolated-field-diagnostic-batch'

def run(mode,name):
    if not __debug__ or mode not in ('base','pair','word','strip') or not name.isascii() or not name.isalnum():
        raise ValueError('expected base, pair, word or strip with new guest name')
    if shutil.disk_usage(av.WORK).free<11*1024**3:
        raise OSError('Insufficient space')
    src=av.WORK/'terra14-trace-detailed'/'planar'/SUFFIX
    nav=av.WORK/'oasis-pack17'/'planar'/SUFFIX if mode=='pair' else src
    expected=NAV if mode=='pair' else BASE
    if mode=='word':
        nav=av.WORK/'oasis-word17'/'planar'/SUFFIX
        expected=WORD
    if mode=='strip':
        nav=av.WORK/'oasis-strip19'/'planar'/SUFFIX
        expected=STRIP
    out=av.WORK/'oasis17'/name
    out.mkdir(parents=True,exist_ok=False)
    dest=out/'planar'/SUFFIX
    dest.mkdir(parents=True)
    meta={}
    for file,digest in [('i30usb.dll',USB),('i30aa.exe',APP),('i30nav.dll',expected)]:
        folder=nav if file=='i30nav.dll' else src
        data=(folder/file).read_bytes()
        meta[file]=json.loads((folder/'abi.json').read_bytes())[file]
        if sha256(data).hexdigest()!=digest or meta[file]['sha256']!=digest:
            raise ValueError(file)
        (dest/file).write_bytes(data)
    if not meta['i30usb.dll']['pipeline_trace']:
        raise ValueError('missing instrumentation')
    (dest/'abi.json').write_text(json.dumps(meta))
    av.OUT=out
    av.USB=dict(av.USB,planar=USB)
    av.PINS=dict(av.PINS,**{'i30nav.dll':expected})
    return av.main('planar',name)

if __name__=='__main__':
    sys.exit(run(*sys.argv[1:]))
