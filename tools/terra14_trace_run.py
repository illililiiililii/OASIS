"""Run a pinned trace/control PE on a new virtual guest; never use physical USB."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import av13_virtual

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('mode', choices=('trace','control'))
p.add_argument('name')
p.add_argument('--usb-sha256', required=True)
p.add_argument('--nav-sha256', required=True)
p.add_argument('--lcd-samples', action='store_true')
a = p.parse_args()
root = Path('D:/GD13MY-Dev-Interim/Workspace/terra14-' + ('trace-detailed' if a.mode == 'trace' else a.mode))
source = root/'planar'/('isolated-field-diagnostic-pipeline-trace-batch'
                         if a.mode == 'trace' else 'isolated-field-diagnostic-batch')
for name, expected in (('i30usb.dll',a.usb_sha256),('i30nav.dll',a.nav_sha256)):
    if sha256((source/name).read_bytes()).hexdigest() != expected:
        raise ValueError('PE digest mismatch: '+name)
abi = json.loads((source/'abi.json').read_bytes())
if bool(abi['i30usb.dll'].get('pipeline_trace')) != (a.mode == 'trace'):
    raise ValueError('Trace flag mismatch')
if a.mode == 'trace':
    dest = root/'planar'/'isolated-field-diagnostic-batch'
    if not dest.exists():
        shutil.copytree(source, dest)
    elif any((dest/n).read_bytes() != (source/n).read_bytes() for n in ('i30usb.dll','i30nav.dll','abi.json')):
        raise ValueError('Different aliased PE')
av13_virtual.OUT = root
av13_virtual.USB = dict(av13_virtual.USB, planar=a.usb_sha256)
av13_virtual.PINS = dict(av13_virtual.PINS, **{'i30nav.dll':a.nav_sha256})
if a.lcd_samples:
    from terra14_lcd_run import install
    install(a.name)
raise SystemExit(av13_virtual.main('planar', a.name))
