"""Build only the ARM frame ownership probe in a private temporary directory."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import os
import json
import emulate_ce_usb
from verify_gd13my_accel import AccelProbe,EXIT_API,EXPERIMENTS,ROOT,build,rom_exports


def run():
    if not __debug__:
        raise ValueError('full verification required')
    evidence=Path(os.environ['GD13MY_HOME_EXPORTS']).resolve(strict=True)
    compiler=Path(os.environ['GD13MY_HOME_CC']).resolve(strict=True)
    units=tuple(EXPERIMENTS/k for k in ('ce_dsp_frame_lease.c','ce_dsp_frame_lease_probe.c'))
    with TemporaryDirectory(dir=ROOT/'build') as td,patch.object(emulate_ce_usb,'FORMAT',evidence):
        out=Path(td)
        target,_=build(compiler,out,out,rom_exports(evidence),'i30-frame-lease96',
                       EXIT_API,units,flags=('-Wall','-Wextra','-Werror'))
        report=AccelProbe(target).verify()
        assert len(report['logs'])==1 and 'display fallback passed' in report['logs'][0]
        return dict(physical=False,simulation='ARM callback doubles',checks=report['logs'])


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
