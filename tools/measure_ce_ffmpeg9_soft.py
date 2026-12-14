"""Reuse trial8 checks under a scalar-only emulated CPU, including the DD provider."""
import runpy
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from build_ce_ffmpeg_trial import patch


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    with TemporaryDirectory() as root:
        script = Path(root)/'measure_ce_ffmpeg.py'
        shutil.copy(Path(__file__).with_name(script.name),script)
        patch(script,[
            ("'bf6ab7a24754b679368e0839eb17aa043303db3697a399baa15468d86b754f76',\n            '7476ab8809fcab21445810b6f6aa33667c90f021594e04310ce77d694257b9e3'",
             "'29ab9bb4ff3055d2d43d8b0d011479ac0a9e4bd72e70dd2097c1eceed1b699b8',"),
            ('if args.pe and sha256','if not args.pe or sha256'),
            ('pack(\'<6I\',0x46465438','pack(\'<6I\',0x534f4654'),
            ("return int(self.mode != 'no-neon')",'return 0'),
            ('0x30000000+pack if neon else 0','0x30000000+pack if packed else 0'),
        ])
        patch(script,[
            ("p.add_argument('--pe',type=Path)", "p.add_argument('--counter',type=Path)\n    p.add_argument('--pe',type=Path)"),
            ("    start, cpu = perf_counter_ns(), process_time_ns()", """
    counters = []
    if args.counter:
        from ctypes import CDLL, byref, c_size_t, c_uint64
        from unicorn import UC_HOOK_BLOCK
        from unicorn.unicorn_py3.unicorn import uclib
        lib = CDLL(str(args.counter.resolve(strict=True)))
        for uc in (guest.cpu,guest.overlay.t.cpu):
            counters.append(c_uint64())
            handle = c_size_t()
            status = uclib.uc_hook_add(uc._uch,byref(handle),UC_HOOK_BLOCK,lib.count9,
                                       byref(counters[-1]),c_uint64(1),c_uint64(0))
            assert status == 0
    start, cpu = perf_counter_ns(), process_time_ns()"""),
            ('return dict(presented=guest.projected', 'return dict(block_bytes=[x.value for x in counters],presented=guest.projected'),
        ])
        source = script.read_text()
        for name, value in [('C1_C0_2','0xf00000'),('FPEXC','1 << 30')]:
            for space in [' ','']:
                previous = f'cpu.reg_write(UC_ARM_REG_{name},{space}{value})'
                source = source.replace(previous, f'cpu.reg_write(UC_ARM_REG_{name},0)')
            assert source.count(f'cpu.reg_write(UC_ARM_REG_{name},0)') == 3
        script.write_text(source)
        runpy.run_path(str(script),run_name='__main__')
