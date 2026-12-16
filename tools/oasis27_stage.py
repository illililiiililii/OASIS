"""Build two local, pinned PC-only OEM trees. No physical USB access."""
from oasis27_side import OUT, OEM, ARCHIVE_NAMES, disk_usage, file_hash
from stage_gd13my_media import inventory, verify_copy, stage_install
from build_gd13my_bench_metadata import derive
import json

PINS=('e292b9fb877ea1a59813e6921665b4af3973fa574308c47e36174632be5c035b',
      'e6709acfad465153d2c1fe6d6aa5dce8d3b1262a625409665b9253bdf2eeaf88')

if __name__=='__main__':
    if not __debug__ or OUT.resolve()!=OUT or disk_usage(OUT).free<16*1024**3:
        raise ValueError('Local PC staging space required')
    for name in ('install','return'):
        root=OUT/name
        assert root.resolve()==root and not (root/'USB').exists()
        archive=root/'archive'
        assert archive.resolve()==archive
        if name=='install':
            assert tuple(file_hash(archive/n) for n in ARCHIVE_NAMES)==PINS
        for key,data in derive(OEM,archive,side_return=name=='return').items():
            with (archive/key).open('xb') as f:
                f.write(data)
        usb=root/'USB'
        usb.mkdir()
        files=stage_install(usb,OEM,inventory(OEM),archive,root,side_return=name=='return')
        assert len(files)==verify_copy(usb,files)==44
        (root/'manifest.json').write_text(json.dumps({'files':files},indent=2))
        print(name,file_hash(root/'manifest.json'),flush=True)
