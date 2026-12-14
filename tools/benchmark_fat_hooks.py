"""Compare traced/untraced .061 ARM FAT loop in Unicorn; no disk devices."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import time
import types


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--astra-repo', required=True, type=Path)
    p.add_argument('--firmware', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    args = p.parse_args()
    sys.path.insert(0, str(args.astra_repo / 'tools'))
    from media7_arm import Arm, app_files
    source = subprocess.check_output(['git', '-C', str(args.astra_repo), 'show', 'fe25087:tools/verify_av8.py'])
    module = types.ModuleType('pinned_verify_av8')
    exec(compile(source, 'fe25087:tools/verify_av8.py', 'exec'), module.__dict__)
    app, = (data for name, data in app_files((args.firmware/'APP.hdr').read_bytes(),
             (args.firmware/'APP.spd.000').read_bytes()) if Path(name).stem.lower() == 'gddmedia')
    samples = []
    for hooks in (False, True, True, False, False, True):
        vm = Arm(app)
        add, delete, run = vm.cpu.hook_add, vm.cpu.hook_del, vm.run
        sentinel = object()
        if not hooks:
            def hook_add(kind, callback, *a, **kw):
                return sentinel if getattr(callback, '__name__', '') == 'tick' else add(kind, callback, *a, **kw)
            def hook_del(handle):
                return None if handle is sentinel else delete(handle)
            vm.cpu.hook_add, vm.cpu.hook_del = hook_add, hook_del
        measured = []
        def timed(offset, *a, **kw):
            before, cpu = time.perf_counter_ns(), time.process_time_ns()
            result = run(offset, *a, **kw)
            if offset == 0xc02ce8f0 - vm.base:
                measured.append({'wall_ns': time.perf_counter_ns()-before,
                                 'host_cpu_ns': time.process_time_ns()-cpu})
            return result
        vm.run = timed
        output = StringIO()
        with redirect_stdout(output):
            module.fat(vm, args.firmware)
        if len(measured) != 5:
            raise ValueError('unexpected number of FAT loop trials')
        samples.append({'per_instruction_hook': hooks, 'lengths': [1, 16, 256, 1024, 16],
                        'runs': measured, 'output': output.getvalue()})
    with args.output.open('x', encoding='utf-8') as out:
        json.dump({'scope': 'Unicorn ARM code; FAT lookup and locks mocked; not physical timing',
                   'samples': samples}, out, indent=2)
        out.write('\n')


if __name__ == '__main__':
    main()
