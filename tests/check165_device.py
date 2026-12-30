"""Check that only the enhanced SW build advertises passive route events."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from check158_device import build, ROOT


def compare():
    if not __debug__:
        raise ValueError('require assertions')
    ref = ROOT/'docs/research/gd13my-hardware-acceleration/oasis91/camera162-device.json'
    with TemporaryDirectory() as temp:
        pairs = []
        for route in (False, True):
            folder = Path(temp)/('enhanced' if route else 'base')
            pairs.append(build(folder, False, route_status=route))
            dll = (folder/'out/i30usb.dll').read_bytes()
            for label in ('61.Service', '77.Monitor', '77.Wave', '96.MusicBT', '96.MusicUSB', '61.SW'):
                assert (('OASIS.'+label+'\0').encode('utf-16le') in dll) == route, label
            for label in ('61.DSP', '96.MusicBT.GuideUSB'):
                assert ('OASIS.'+label+'\0').encode('utf-16le') not in dll
    base, enhanced = pairs
    assert base[0] == json.loads(ref.read_bytes())['files']
    assert base[1:] == enhanced[1:]
    assert [k for k in base[0] if base[0][k]!=enhanced[0][k]] == ['i30usb.dll']
    return dict(physical=False,installed=False,release=False,reference=ref.name,
                files=enhanced[0],same_imports=len(enhanced[1]),exports=enhanced[2],
                usb_cases=sorted(enhanced[3]),controls=10)


if __name__ == '__main__':
    print(json.dumps(compare(),indent=2))
