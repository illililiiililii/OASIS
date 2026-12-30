"""One new AAC DLL in a private PC63 route170 RAM overlay. No release pin changes."""
from hashlib import sha256
import json
import sys

from check172_build import DIR,PIN
from check111_controls import Controls,TAGS,ROOT,renderer,main
from check112_audit import audit
from check89_live import v,read_sectors,mount,config,PREF,describe,runs,read_files
from oasis91_runtime import SYMBOLS,interface

NEW='d4f1b7dd2a3da3f1e7dcb0ccc51f31702c356ea75e6ea1fa4785978a17754483'


def install(image,sectors):
    if not __debug__ or not isinstance(image,v.AppPartitionOverlay):
        raise ValueError('private .061 overlay required')
    name='i30lc50.dll'
    path='/Application/NAVI/'+name
    blob=(DIR/name).read_bytes()
    assert sha256(blob).hexdigest()==NEW and len(blob)==904704
    interface(blob,SYMBOLS[name])
    parts,_=read_sectors(image,[])
    def chain(fs):
        return list(fs.fs.get_cluster_chain(fs._get_dir_entry(path).get_cluster()))
    with mount(image,parts,sectors,0,True) as fs:
        expected=read_files(fs)
        assert expected[path.casefold()].hex()==PIN
        expected[path.casefold()]=bytes.fromhex(NEW)
        before=chain(fs)
        media=describe(fs)[0]
        assert len(before)==1725
        with fs.openbin(path,'r+') as f:
            assert f.write(blob)==len(blob)
    with mount(image,parts,sectors,0) as fs:
        after=chain(fs)
        assert after[:-42]==before and len(after)==len(set(after))==1767
        assert read_files(fs)==expected and describe(fs)[0]==media
    assert sha256(config(image,parts,sectors)).hexdigest()==PREF
    image.seek(0)
    return dict(sha256=NEW,physical=False,media_unchanged=True,preserved=len(before),runs=runs(after))


def run(n):
    tag=TAGS[63]+n
    if not __debug__ or not n.startswith('172') or not n.isascii() or not n.isdecimal() or (ROOT/tag).exists():
        raise ValueError('fresh isolated controls trial required')
    target,pin,_=renderer.FRESH
    assert sha256(target.read_bytes()).hexdigest()==pin
    main(tag,'retire','stages',guest=Controls,home=True,renderer=63,route170=True,rotations172=True)
    r=audit(n)
    previous=json.loads((ROOT/(TAGS[63]+'1701')/'route170.json').read_bytes())
    assert r['visits']==23 and r['frames']==42 and r['aac']==66 and r['guide']==12
    for key in ('visit12-media','visit17-media','visit21-full-map'):
        assert r['rgb'][key]==previous['rgb'][key],key
    with (ROOT/tag/'route172.json').open('x') as f:
        json.dump(r,f,indent=2)
    print('verified172',n,flush=True)


if __name__=='__main__':
    n,=sys.argv[1:]
    run(n)
