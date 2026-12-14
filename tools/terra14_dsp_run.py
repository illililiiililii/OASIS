"""Request DSP in one virtual guest without claiming real DSP computation."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import av13_virtual

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('name')
p.add_argument('--usb-sha256', required=True)
p.add_argument('--nav-sha256', required=True)
p.add_argument('--detail', action='store_true')
a = p.parse_args()
root = Path('D:/GD13MY-Dev-Interim/Workspace/terra14-dspdetail' if a.detail else
            'D:/GD13MY-Dev-Interim/Workspace/terra14-dsp')
source = root/'isolated-dsp-experiment-field-diagnostic-pipeline-trace-batch'
for name, expected in (('i30usb.dll',a.usb_sha256),('i30nav.dll',a.nav_sha256)):
    if sha256((source/name).read_bytes()).hexdigest() != expected:
        raise ValueError('PE digest mismatch: '+name)
dest = root/'planar'/'isolated-field-diagnostic-batch'
if not dest.exists():
    dest.parent.mkdir(exist_ok=True)
    shutil.copytree(source, dest)
elif any((dest/n).read_bytes() != (source/n).read_bytes() for n in ('i30usb.dll','i30nav.dll','abi.json')):
    raise ValueError('Different aliased PE')
av13_virtual.OUT = root
av13_virtual.USB = dict(av13_virtual.USB, planar=a.usb_sha256)
av13_virtual.PINS = dict(av13_virtual.PINS, **{'i30nav.dll':a.nav_sha256})
original = av13_virtual.v.main

def dsp_main():
    i = sys.argv.index('--acceleration')
    if sys.argv[i+1] != 'directdraw':
        raise ValueError('Unexpected acceleration')
    sys.argv[i+1] = 'dsp'
    return original()

av13_virtual.v.main = dsp_main
raise SystemExit(av13_virtual.main('h264bsd', a.name))
