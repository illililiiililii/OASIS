"""Create a PC-only mid-duration fixture from the checked diagnostic ZIP."""
import json
import sys
from zipfile import ZipFile
from gates44_media import ROOT,validate
from gates43_guest import main


def prepare(bundle):
    archive=ROOT/'OASIS44-sw-HOLD.zip'
    validate(archive,'sw')
    tree=bundle/'USB'
    tree.mkdir(parents=True)
    with ZipFile(archive) as z:
        z.extractall(tree)
    (tree/'OASIS43/MID.RUN').touch(exist_ok=False)
    hashes=validate(tree,'sw','mid')
    files={p.relative_to(tree).as_posix().lower():p for p in tree.rglob('*') if p.is_file()}
    manifest={k:dict(bytes=files[k].stat().st_size,sha256=v) for k,v in hashes.items()}
    (bundle/'manifest.json').write_text(json.dumps(dict(files=manifest),indent=2)+'\n')


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3 or not all(n.isalnum() for n in sys.argv[1:]):
        raise ValueError('fresh fixture ID and guest run ID')
    prepare(ROOT/sys.argv[1])
    raise SystemExit(main(sw44=True))
