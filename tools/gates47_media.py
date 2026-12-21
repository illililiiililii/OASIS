"""PC scratch files only. Validate each isolated profile against reviewed pins."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from gates44_media import WORK, OLD, expected, validate_pins

ROOT = WORK/'astra47'
PINS = {
    'gate0_probe':'eb69e282da7b0bf57181a82a12622a4946abae31e0c14855e3e7fd09f155071b',
    'ddraw_caps':'35f83c13cd654ef71807795d8fbadd146cbc4ba8d03a05c60bb09b141ba85857',
    'wave_caps':'ddbf2dcbbd1ddf96eb1f2d75f22e7675bd1438c026d430c5a70354fbefb48e94',
}


def validate(base, name):
    pins = expected('gate0') if name=='gate0_probe' else {}
    pins['oasis43/'+name+'.exe'] = PINS[name]
    pins['oasis43/'+name+'.log'] = sha256(('OASIS43 '+name+' NEW\r\n').encode()).hexdigest()
    return validate_pins(base,pins)


def build_all(label):
    from build_gates43 import build
    if not label.isalnum() or not __debug__:
        raise ValueError('fresh local build ID required')
    root = ROOT/label
    root.mkdir()
    for name in PINS:
        bundle = root/name
        folder = bundle/'USB/OASIS43'
        folder.mkdir(parents=True)
        abi = build(name,folder,gate47=True)
        if name=='gate0_probe':
            copyfile(OLD/'OASIS43/BearSSL.txt',folder/'BearSSL.txt')
        pins = validate(bundle/'USB',name)
        files = {p:dict(bytes=(bundle/'USB'/p).stat().st_size,sha256=h) for p,h in pins.items()}
        (bundle/'manifest.json').write_text(json.dumps(dict(files=files),indent=2)+'\n')
        archive = root/('OASIS47-'+name+'-HOLD.zip')
        with ZipFile(archive,'x') as z:
            for src in sorted(folder.iterdir()):
                z.writestr(ZipInfo('OASIS43/'+src.name),src.read_bytes(),compress_type=ZIP_DEFLATED)
        validate(archive,name)
        abi['archive']=sha256(archive.read_bytes()).hexdigest()
        (bundle/'abi.json').write_text(json.dumps(abi,indent=2)+'\n')
        print(archive.name,abi['archive'])


if __name__=='__main__':
    ap=ArgumentParser()
    ap.add_argument('profile',choices=['build',*PINS])
    ap.add_argument('path')
    args=ap.parse_args()
    if args.profile=='build':
        build_all(args.path)
    else:
        print(validate(Path(args.path),args.profile))
