"""Samsung AA on the pinned PC bench. No image or phone data is saved."""
from argparse import ArgumentParser, Namespace
from pathlib import Path
from hashlib import sha256
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'tests'))
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_R0, UC_ARM_REG_R1
import phone20 as bench
from oasis_stock_core import run
from sps15 import inspect


class MemoryStream:
    def __init__(self):
        self.units = []

    def sample(self, cpu, pc, size, context):
        address = cpu.reg_read(UC_ARM_REG_R0)
        count = cpu.reg_read(UC_ARM_REG_R1)
        if not 0 < count <= 524288 or len(self.units) >= 64:
            raise ValueError('unexpected CE packet')
        self.units.append(bytes(cpu.mem_read(address, count)))

    def read_bytes(self):
        return b''.join(self.units)


def receive(count):
    if not __debug__ or not 2 <= count <= 30 or sha256(bench.DLL.read_bytes()).hexdigest() != bench.DIGEST:
        raise ValueError('unexpected trial configuration')
    bench.ce.FORMAT = Path('D:/GD13MY-Dev-Interim/Tools/phase1-rom.json')
    guest = bench.Direct(bench.bench_files(), count)
    stream = MemoryStream()
    step = guest.table10['decoder_step']
    guest.cpu.hook_add(UC_HOOK_CODE, stream.sample, begin=step, end=step)
    link = bench.acquire(bench.PyUsb(bench.libusb_path()), '1-1', True)
    try:
        row = guest.trial(link)
    finally:
        link.close()
    print(row, flush=True)
    if row['error'] or len(row['stages']) != 5 or not row['retired'] or row['presented'] < count:
        raise ValueError('incomplete AA session')
    info = inspect(stream.read_bytes())
    sps = info['sps']
    print('picture count', count, 'packet sizes', list(map(len, stream.units)), info, flush=True)
    if (sps['visible'] != [800,480] or sps['profile_idc'] != 66 or sps['level_idc'] != 31
            or not info['idr'] or not sps['frame_mbs_only'] or sps['max_num_ref_frames'] > 1):
        raise ValueError('unsupported phone stream')
    return stream


def verify(args, stream):
    result = run(Namespace(bridge=args.bridge, lib=args.lib, pa=0x60100000,
                           cycles=50000000*args.frames, request=None, follow=True, query=True,
                           model=True, low=True, explore=True, stream=stream, frames=args.frames,
                           width=800, height=480, dump=None))
    rows = result['frames']
    print('reason', result['reason'], 'faults', result['faults'][:1], 'frames', len(rows), flush=True)
    for i, (frame, reply) in enumerate(zip(rows, result['vid']['responses'])):
        print(i, reply, [frame.get('internal_'+c+'_errors') for c in 'yuv'],
              frame['black'], frame['y_errors'], frame['uv_errors'], flush=True)
    assert not result['faults'] and len(rows) == len(result['vid']['responses']) == args.frames
    for i, (frame, reply) in enumerate(zip(rows, result['vid']['responses'])):
        assert reply['status'] == 0 and reply['consumed'] == reply['submitted']
        assert all(frame['internal_'+c+'_errors'] == 0 for c in 'yuv')
        assert frame['black'] if not i else not (frame['y_errors'] or frame['uv_errors'])


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--lib', type=Path, required=True)
    parser.add_argument('--bridge', type=Path, required=True)
    parser.add_argument('--frames', type=int, default=8)
    parser.add_argument('--samsung-port', choices=['1-1'], required=True)
    opts = parser.parse_args()
    verify(opts, receive(opts.frames))
