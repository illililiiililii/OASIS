"""Same product SW settings, compare the two USB guidance handoff implementations."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from check158_device import build, ROOT


def compare():
    if not __debug__:
        raise ValueError('require checks')
    previous = ROOT/'docs/research/gd13my-hardware-acceleration/oasis91/worker160-device.json'
    with TemporaryDirectory() as folder:
        before = build(Path(folder)/'a', False, restore_camera_baseline=True)
        after = build(Path(folder)/'b', False)
    assert before[0] == json.loads(previous.read_bytes())['files']
    assert before[1:] == after[1:]
    assert [name for name in after[0] if after[0][name] != before[0][name]] == ['i30usb.dll']
    return dict(physical=False, installed=False, release=False, reference=previous.name,
                files=after[0], same_imports=len(after[1]), exports=after[2],
                usb_cases=sorted(after[3]), controls=10)


if __name__ == '__main__':
    print(json.dumps(compare(), indent=2))
