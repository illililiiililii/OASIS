"""SW-only media. Never write to a physical device."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from gates44_media import expected,validate_pins,PROFILES,OLD,WORK

ROOT=WORK/'astra46'
SW='69c4d245b9f47b4da0c505b058de03a96b8fab67d93ebe81f094a8fc5a00438f'
ARCHIVE=ROOT/'OASIS46-sw-HOLD.zip'


def validate(path,mode='short',method='pair'):
    pins=expected('sw',mode)
    pins['oasis43/sw_decode_bench.exe']=SW
    if method!='pair':
        if method not in ('base','fast'):raise ValueError('unknown method')
        pins['oasis43/'+method+'.run']=sha256(b'').hexdigest()
    return validate_pins(path,pins)


def package(build):
    if not build.isalnum():raise ValueError('build ID')
    files={}
    for name in PROFILES['sw']:
        src=ROOT/build if name.endswith('.exe') else OLD/'OASIS43'
        files['OASIS43/'+name]=(src/name).read_bytes()
    assert sha256(files['OASIS43/sw_decode_bench.exe']).hexdigest()==SW
    with ZipFile(ARCHIVE,'x') as z:
        for name,data in files.items():
            z.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED)
    validate(ARCHIVE)
    print(ARCHIVE.name,sha256(ARCHIVE.read_bytes()).hexdigest())


def stage(label):
    if not label.isalnum():raise ValueError('label')
    validate(ARCHIVE)
    root=ROOT/label
    (root/'USB/OASIS43').mkdir(parents=True)
    with ZipFile(ARCHIVE) as z:
        for name in PROFILES['sw']:
            (root/'USB/OASIS43'/name).write_bytes(z.read('OASIS43/'+name))
    (root/'USB/OASIS43/MID.RUN').touch()
    pins=validate(root/'USB','mid')
    files={p:dict(bytes=(root/'USB'/p).stat().st_size,sha256=h) for p,h in pins.items()}
    (root/'manifest.json').write_text(json.dumps(dict(files=files),indent=2)+'\n')


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    ap=ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('package','stage','check'))
    ap.add_argument('path')
    ap.add_argument('--mode',choices=('short','mid','long'),default='short')
    ap.add_argument('--method',choices=('base','fast','pair'),default='pair')
    args=ap.parse_args()
    if args.action=='package':package(args.path)
    elif args.action=='stage':stage(args.path)
    else:print(json.dumps(validate(Path(args.path),args.mode,args.method),indent=2))
