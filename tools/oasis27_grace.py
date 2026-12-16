"""OASIS isolated ARM bench builds only. No phone or installed image."""
from pathlib import Path
import os
import shutil
import sys
import tempfile
import build_ce_usb as ce

if __name__ == '__main__':
    import argparse
    import json
    cli = argparse.ArgumentParser()
    cli.add_argument('dest', type=Path)
    cli.add_argument('--guard-only',action='store_true')
    cli.add_argument('--return29', action='store_true')
    options = cli.parse_args()
    if options.return29 and options.guard_only:
        cli.error('Choose a single experiment')
    dest = options.dest.resolve()
    root = ce.ROOT
    deps = root.parent / 'Workspace/work/renew-26-rear-nav-check/dependencies'
    with tempfile.TemporaryDirectory() as tmp:
        ce.ROOT = Path(tmp)
        src = ce.ROOT / 'src/ce'
        shutil.copytree(root / 'src/ce', src)
        if options.guard_only:
            path=src/'ce_aa_usb_client.c'
            path.write_bytes(b'#define OASIS_SINGLE_ATTACH27 1\n'+path.read_bytes())
        else:
            for name in ('ce_aa_projection.c', 'ce_aa_native_display.cpp'):
                path = src / name
                flags = b'#define OASIS_GRACE19 1\n'
                if options.return29 and name == 'ce_aa_projection.c':
                    flags += b'#define I30_RETURN15_TRIAL 1\n#define I30_TRACE16 1\n'
                path.write_bytes(flags + path.read_bytes())
        sys.argv[1:] = ['--compiler', os.environ['GD13MY_HOME_CC'],
                        '--rom-exports', os.environ['GD13MY_HOME_EXPORTS'],
                        '--bearssl-source', str(deps / 'bearssl-0.6'),
                        '--h264-source', str(deps / 'h264bsd'),
                        '--night-sensor', '--audio-playback', '--audio-capture',
                        '--aoa-manufacturer', 'Hyundai', '--runtime-acceleration',
                        '--directdraw-output', '--neon-bgra-opt-in', '--video-worker',
                        '--device-build', str(dest)]
        ce.main()
