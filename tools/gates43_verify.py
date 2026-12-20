"""Verify the private kit and offline recovery sources. No media writes."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from audit_gd13my_normal_tree import verify
from build_ce_recovery_reader import PIN as RECOVERY
from oasis26_oem import WORK, OEM, file_hash
from stage_gd13my_media import host_files
from gates43_guest import PIN


def recovery():
    idx=json.loads((WORK.parent/'Reports/renew-27-media-index.json').read_text(encoding='utf-8-sig'))
    normal=idx['normal_restore']
    report=verify(Path(normal['tree']),Path(normal['manifest']))
    assert report['role']=='stock' and report['expected_files']==44
    # The historical "stock" pin belongs to the modified rollback plan,
    # not to the factory distribution. Check their inventories separately.
    from build_gd13my_bench_metadata import verify_inventory
    original=host_files(OEM)
    known=json.loads(Path(normal['manifest']).read_bytes())['files']
    assert original.keys()==known.keys()
    delta={k:file_hash(p) for k,p in original.items() if k in
           ('i30_2013.ver','gd13my/install.crc','gd13my/install.ini')}
    assert all(file_hash(p)==known[k]['sha256'] for k,p in original.items() if k not in delta)
    assert len(delta)==3 and all(v!=known[k]['sha256'] for k,v in delta.items())
    # Locally observed .061 source values, not a manufacturer's signature.
    assert delta=={
        'i30_2013.ver':'0c7015aa0ee9295f7fb5c08a85c6465be9157387f074af2506e03e714233f6a9',
        'gd13my/install.crc':'c7bfc0af14380a7bdf75a8c00b122732e046f5b578f59ff5bbe37250c555eae1',
        'gd13my/install.ini':'6d1e4a7ab827b00d9ddb4daa39a9348265996d3bba37c4a172c920db83c01f68'}
    verify_inventory(OEM,OEM/'GD13MY',{k.split('/')[-1]:original[k].read_bytes() for k in delta})
    report['role']='PC rollback with modified installation metadata'
    report['manifest']=file_hash(Path(normal['manifest']))
    backup=idx['independent_recovery']
    manifest=Path(backup['manifest'])
    assert file_hash(manifest)==RECOVERY
    expected=json.loads(manifest.read_bytes())['files']
    files=host_files(Path(backup['tree']))
    assert files.keys()==expected.keys() and len(files)==57
    for k,p in files.items():
        assert file_hash(p)==expected[k]['sha256'],k
    return dict(pc_rollback=report,factory_files=len(original),factory_delta=delta,independent_sha256=RECOVERY,independent_files=len(files))


def kit(root,archive=None):
    manifest=root/'manifest.json'
    assert file_hash(manifest)==PIN
    expected=json.loads(manifest.read_bytes())['files']
    tree=root/'USB'
    files=host_files(tree)
    assert files.keys()==expected.keys() and len(files)==9
    assert [d.relative_to(tree).as_posix() for d in tree.rglob('*') if d.is_dir()]==['OASIS43']
    for k,p in files.items():
        assert expected[k]==dict(bytes=p.stat().st_size,sha256=file_hash(p)), k
    if archive:
        with ZipFile(archive) as z:
            assert z.testzip() is None
            assert sorted(z.namelist())==sorted(p.relative_to(tree).as_posix() for p in files.values())
            for k,p in files.items():
                assert sha256(z.read(p.relative_to(tree).as_posix())).hexdigest()==expected[k]['sha256']
    return dict(manifest_sha256=PIN,files=expected,zip_sha256=file_hash(archive) if archive else None)


if __name__=='__main__':
    if not __debug__:raise ValueError('requires assertions')
    if sys.argv[1:]==['--recovery']:
        print(json.dumps(recovery(),indent=2))
    elif len(sys.argv) in (2,3):
        print(json.dumps(kit(*map(Path,sys.argv[1:])),indent=2))
    else:
        raise ValueError('--recovery or bundle [archive]')
