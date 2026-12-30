"""Both product profiles after WaveOut lease replacement. No enrollment, phone or disk image."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from check158_device import ROOT,build


def compare():
    if not __debug__:
        raise ValueError('require ARM and ABI checks')
    docs=ROOT/'docs/research/gd13my-hardware-acceleration/oasis91'
    results={}
    with TemporaryDirectory() as tmp:
        for name,reference in [('base','camera162-device.json'),('enhanced','wave168-device.json')]:
            ref=json.loads((docs/reference).read_bytes())
            folder=Path(tmp)/name
            files,imports,exports,cases=build(folder,False,route_status=name=='enhanced')
            raw=(folder/'out/i30usb.dll').read_bytes()
            assert [p for p in files if files[p]!=ref['files'][p]]==['i30usb.dll']
            for label in ('61.Service','77.Monitor','77.Wave','96.MusicBT','96.MusicUSB','61.SW'):
                assert (('OASIS.'+label+'\0').encode('utf-16le') in raw)==(name=='enhanced')
            for label in ('61.DSP','96.MusicBT.GuideUSB'):
                assert ('OASIS.'+label+'\0').encode('utf-16le') not in raw
            if name=='base':
                abi=imports,exports,cases
            else:
                assert abi==(imports,exports,cases)
            assert len(imports)==ref['same_imports'] and exports==ref['exports']
            assert sorted(cases)==ref['usb_cases'] and ref['controls']==10
            results[name]=dict(reference=reference,prior=ref['files']['i30usb.dll'],files=files)
    return dict(physical=False,installed=False,release=False,identity=False,
                imports=len(imports),exports=exports,usb_cases=sorted(cases),controls=10,**results)


if __name__=='__main__':
    print(json.dumps(compare(),indent=2))
