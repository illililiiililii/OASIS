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
    cli.add_argument('--batch', type=int, choices=(4096,8192), default=4096)
    options = cli.parse_args()
    dest = options.dest.resolve()
    root = ce.ROOT
    deps = root.parent / 'Workspace/work/renew-26-rear-nav-check/dependencies'
    with tempfile.TemporaryDirectory() as tmp:
        ce.ROOT = Path(tmp)
        src = ce.ROOT / 'src/ce'
        shutil.copytree(root / 'src/ce', src)
        for name in ('ce_aa_projection.c', 'ce_aa_native_display.cpp'):
            path = src / name
            path.write_bytes(b'#define OASIS_GRACE19 1\n' + path.read_bytes())
        if options.batch != 4096:
            client = src / 'ce_aa_usb_client.c'
            data = client.read_bytes()
            if data.count(b'USB_BATCH_BYTES = 4096') != 1:
                raise ValueError('USB request bound changed')
            client.write_bytes(data.replace(b'USB_BATCH_BYTES = 4096', b'USB_BATCH_BYTES = 8192'))
        sys.argv[1:] = ['--compiler', os.environ['GD13MY_HOME_CC'],
                        '--rom-exports', os.environ['GD13MY_HOME_EXPORTS'],
                        '--bearssl-source', str(deps / 'bearssl-0.6'),
                        '--h264-source', str(deps / 'h264bsd'),
                        '--night-sensor', '--audio-playback', '--audio-capture',
                        '--aoa-manufacturer', 'Hyundai', '--runtime-acceleration',
                        '--directdraw-output', '--neon-bgra-opt-in', '--video-worker',
                        '--field-accel-detail', '--worker-exchange', '--video-batch-read', str(dest)]
        ce.main()
        if options.batch != 4096:
            abi = dest.with_name(dest.name+'-field-diagnostic-exchange-worker-batch') / 'abi.json'
            values = json.loads(abi.read_bytes())
            values['i30usb.dll']['oasis19_read_limit'] = options.batch
            abi.write_text(json.dumps(values, indent=2))
