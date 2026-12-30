"""Build the same device ABI twice with only the wave backend changed. PC only."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

import build_ce_usb as ce
import emulate_ce_usb as emu

BASE = 'bc203e76c82d1e776482e6d0c072082cf3dc111b'
ROOT = ce.ROOT


def build(work, old, *, restore_camera_baseline=False, route_status=False):
    source = work/'src/ce'
    shutil.copytree(ROOT/'src/ce', source)
    if restore_camera_baseline:
        assert not old
        for name in ('ce_aa_projection.c', 'experiments/ce_guidance_channels.h'):
            data = subprocess.check_output(
                ['git', 'show', 'd57702125031a5d52af1f49a456a1358e096e7ea:src/ce/'+name], cwd=ROOT)
            (source/name).write_bytes(data)
    if old:
        for name in ('ce_wave.c', 'ce_wave.h'):
            data = subprocess.check_output(['git', 'show', BASE+':src/ce/'+name], cwd=ROOT)
            (source/name).write_bytes(data)
    deps = ROOT.parent/'Workspace/work/renew-26-rear-nav-check/dependencies'
    rom = Path(os.environ['GD13MY_HOME_EXPORTS'])
    out = work/'out'
    with patch.object(ce, 'ROOT', work), patch.object(emu, 'FORMAT', rom):
        meta = ce.build(Path(os.environ['GD13MY_HOME_CC']), out,
                        deps/'bearssl-0.6', deps/'h264bsd', rom_evidence=rom,
                        night_sensor=True, audio_playback=True, audio_capture=True,
                        runtime_acceleration=True, video_worker=True, bounded_exit=True,
                        aoa_manufacturer='Hyundai', device_build=True,
                        usb_guidance=True, playback_four=True, device_route_status=route_status)
        assert set(meta) == {'i30usb.dll', 'i30aa.exe', 'i30nav.dll'}
        row = meta['i30usb.dll']
        assert ('device_route_status' in row) == route_status
        assert row['video_decoder'] == 'h264bsd' and row['vid1_policy'] == 'blocked-no-physical-fence'
        assert row['playback_slots'] == 4 and row['bounded_exit'] and not row['aa_diagnostics']
        assert 'local_mtls_test' not in row and 'custom_peer_validation' not in row
        assert 'identity_binding' not in row and 'guidance_trial_virtual_only' not in row
        imports = {item['name'] for item in row['imports']}
        assert {'waveOutReset', 'waveInReset', 'LocalFree', 'InterlockedCompareExchange'} <= imports
        assert 'DeviceIoControl' not in imports
        files = {}
        for name, info in meta.items():
            data = (out/name).read_bytes()
            assert info['device_build'] and sha256(data).hexdigest() == info['sha256']
            files[name] = dict(bytes=len(data), sha256=info['sha256'])
        print('verified', 'prior' if old else 'current', files['i30usb.dll']['bytes'], flush=True)
        cases = emu.verify_usb_client(out/'i30usb.dll')
        prefs = emu.Settings(out/'i30aa.exe', 'preferences').exercise_preferences()
        assert prefs['controls'] == 10 and prefs['independent_auto_flags']
        return files, row['imports'], sorted(row['exports']), cases


def compare():
    if not __debug__:
        raise ValueError('require all ABI and input checks')
    with TemporaryDirectory() as tmp:
        original = build(Path(tmp)/'old', True)
        candidate = build(Path(tmp)/'new', False)
    before, after = original[0], candidate[0]
    assert original[1:] == candidate[1:]
    assert [name for name in before if before[name] != after[name]] == ['i30usb.dll']
    return dict(physical=False, installed=False, release=False, source=BASE,
                sw_only=True, device_identity=False, device_build=True, simulation=True,
                prior=before, current=after, same_imports=len(candidate[1]),
                exports=candidate[2], usb_cases=sorted(candidate[3]), controls=10)


if __name__ == '__main__':
    print(json.dumps(compare(), indent=2))
