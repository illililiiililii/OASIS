"""Build an isolated, buffered-trace DSP-request test PE; never deploy."""
import os
from pathlib import Path
import sys
import build_ce_usb

work = Path('D:/GD13MY-Dev-Interim/Workspace')
deps = work/'work/renew-26-rear-nav-check/dependencies'
out = work/'terra14-dsp'/'isolated'
if out.parent.exists():
    raise ValueError('Choose a fresh DSP test output')
out.parent.mkdir()
sys.argv = [sys.argv[0], '--compiler', os.environ['GD13MY_HOME_CC'],
            '--rom-exports', os.environ['GD13MY_HOME_EXPORTS'],
            '--bearssl-source', str(deps/'bearssl-0.6'), '--h264-source', str(deps/'h264bsd'),
            '--night-sensor', '--audio-playback', '--audio-capture', '--aoa-manufacturer', 'Hyundai',
            '--runtime-acceleration', '--directdraw-output', '--neon-bgra-opt-in',
            '--field-accel-detail', '--pipeline-trace', '--video-batch-read',
            '--video-decoder', 'dsp', str(out)]
build_ce_usb.main()
