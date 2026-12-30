"""Recheck the product USB build after changing SW worker presentation."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from check158_device import build, ROOT


def run():
    if not __debug__:
        raise ValueError('verified device ABI only')
    doc = ROOT/'docs/research/gd13my-hardware-acceleration/oasis91'
    prior = json.loads((doc/'wave158-device.json').read_bytes())
    assert prior['current']['i30usb.dll']['sha256'] == 'e884445b8b9c41ed91f2d7fd4eaf5477d33c8414e7ea62508bca64f661eddc97'
    with TemporaryDirectory() as tmp:
        files, imports, exports, cases = build(Path(tmp), False)
    assert len(imports) == prior['same_imports'] and exports == prior['exports']
    assert sorted(cases) == prior['usb_cases']
    assert [name for name in files if files[name] != prior['current'][name]] == ['i30usb.dll']
    return dict(physical=False, installed=False, release=False, reference='wave158-device.json',
                files=files, import_count=len(imports), exports=exports, usb_cases=len(cases))


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
