"""Unicorn smoke test of a device-flagged DLL. Never installs it or opens hardware."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile

import build_ce_usb
import emulate_ce_usb
from inspect_ce_pe import inspect, rom_exports
from verify_ce_vid1_matrix import StreamProbe, fixture, decoder, av, planar_bytes


def reject_pc_flags(cc, root):
    header = root/'src/ce/experiments/ce_dsp_video.h'
    for flag in ('STREAM23','KNOWN_STREAM','STOCK_STREAM','PHONE_REPLAY','SYNTHETIC_TEST'):
        check = subprocess.run([cc, '-E', '-DI30_DEVICE_BUILD', '-DI30_VID1_'+flag, header],
                               stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        if check.returncode == 0 or b'PC VID1 fixtures' not in check.stderr:
            raise ValueError(('bad compile guard',flag))
    with tempfile.TemporaryDirectory() as tmp:
        for key in ('_stream23', 'vid1_known_stream', 'vid1_stock_stream'):
            try:
                build_ce_usb.build(cc, Path(tmp)/'out', root, root, device_build=True,
                                   runtime_acceleration=True, **{key:True})
            except ValueError as err:
                if not any(s in str(err) for s in ('VID1 reference stream','Stream23 requires')):
                    raise
            else:
                raise RuntimeError('builder accepted '+key)


def verify(folder, exports):
    dll = folder/'i30usb.dll'
    raw = dll.read_bytes()
    unit = json.loads((folder/'abi.json').read_bytes())[dll.name]
    fresh = inspect(dll, rom_exports(exports))
    if (not unit.get('device_build') or unit.get('vid1_policy')!='blocked-no-physical-fence'
            or unit.get('video_decoder')!='h264bsd' or sha256(raw).hexdigest()!=unit['sha256']
            or unit['imports']!=fresh['imports'] or
            {i['name'] for i in fresh['imports']} & {'DeviceIoControl','SetLastError'}):
        raise ValueError('unconfirmed device policy')
    for name in ('VID1:', 'VID23', 'i30.GD13MY.VID1.Experimental', 'i30sf9.dll'):
        if name.encode('utf-16le') in raw:
            raise ValueError('PC-only dependency: '+name)
    emulate_ce_usb.FORMAT = exports
    packets, _ = fixture(800,480,'baseline',30,2000)
    ref = decoder()
    expected = [planar_bytes(ref.decode(av.Packet(au))[0]) for au in packets]
    for mode in ('X','D','S'):
        probe = StreamProbe(folder, 'device-blocked', 800,480)
        handle = probe.call('i30_video_open_selected', ord(mode))
        if not handle:
            raise ValueError('decoder did not open')
        for au in packets:
            if probe.send(handle,au)!=1:
                raise ValueError(('failed software presentation',mode))
        probe.call('i30_video_close',handle)
        if (probe.outputs!=expected or probe.open_attempts or probe.decodes or probe.buffers
                or probe.allocations or probe.claim_open or probe.device_open or probe.requests):
            raise ValueError(('unexpected pixels, driver access or ownership',mode))
        print(mode,len(expected),'I420 matches, no VID1 or outstanding heap')
    print('checked',unit['sha256'])


if __name__=='__main__':
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('build', type=Path)
    a.add_argument('--compiler', type=Path, required=True)
    a.add_argument('--rom-exports', type=Path, required=True)
    opts = a.parse_args()
    if not __debug__:
        a.error('enable assertions')
    reject_pc_flags(opts.compiler, Path(__file__).resolve().parents[1])
    verify(opts.build, opts.rom_exports)
