"""Run isolated ARM fixture comparisons; does not start WinCE or open physical USB."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--control', required=True, type=Path)
    parser.add_argument('--trace', required=True, type=Path)
    parser.add_argument('--rom-exports', required=True, type=Path)
    parser.add_argument('--openssl', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('output already exists; choose a new filename')
    if not args.output.parent.is_dir():
        parser.error('output directory must already exist')
    if shutil.disk_usage(args.output.parent).free < 8 * 1024**3:
        parser.error('output drive has less than 8 GiB free')
    for build, enabled in ((args.control, False), (args.trace, True)):
        abi = json.loads((build / 'abi.json').read_text(encoding='utf-8'))['i30usb.dll']
        if bool(abi.get('pipeline_trace')) != enabled:
            parser.error(f'incorrect trace flag in {build}')
    tool = Path(__file__).with_name('measure_ce_pipeline.py')
    order = [args.control, args.trace, args.trace, args.control, args.control, args.trace]
    command = [sys.executable, '-B', str(tool), '--rom-exports', str(args.rom_exports),
               '--openssl', str(args.openssl), *(str(p) for p in order)]
    result = subprocess.run(command, check=True, capture_output=True, text=True, encoding='utf-8')
    data = json.loads(result.stdout)
    if len(data['runs']) != 6 or len({r['pixels'] for r in data['runs']}) != 1:
        raise ValueError('incomplete fixture or different output pixels')
    with args.output.open('x', encoding='utf-8') as out:
        json.dump(data, out, indent=2)
        out.write('\n')
    print(f"Saved {len(data['runs'])} fixture runs to {args.output}")


if __name__ == '__main__':
    main()
