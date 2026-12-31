"""Prove that only a fresh cluster extends the lab receiver on the R12 RAM image."""
import json
from audit_gd13my_oem_app import verify_allocation
from gates46_resume import Partition
from check_a011_controls import DRIVER,PREFIX,TRIALS,DRAINED,MIX,overlay,v


def ownership(image,parts,sectors,fs):
    if not __debug__ or not isinstance(image,v.AppPartitionOverlay):
        raise ValueError('private image only')
    part=Partition(image,parts[0]['lba'],sectors)
    assert part.size==524288*512
    part.seek(3072*512)
    assert part.read(4608*512)==part.read(4608*512)
    paths=list(fs.walk.files('/'))
    count=verify_allocation(fs,paths,512000)
    chains={}
    for path in ['/',*fs.walk.dirs('/'),*paths]:
        entry=fs.fs.root_dir if path=='/' else fs._get_dir_entry(path)
        first=entry.get_cluster()
        key=path.casefold()
        assert key not in chains
        chain=tuple(fs.fs.get_cluster_chain(first)) if first else ()
        if not entry.is_directory():
            assert len(chain)==(entry.filesize+511)//512
        chains[key]=chain
    assert sum(map(len,chains.values()))==count
    return chains


def extension(before,after,files):
    added={PREFIX+n:len(buffer) for n,buffer in files.items()}
    assert not before.keys() & added.keys() and after.keys()==before.keys()|added.keys()
    for path,old in before.items():
        new=after[path]
        if path==DRIVER:
            assert len(old)==497 and new[:-1]==old
        elif path==PREFIX.rstrip('/'):
            assert new[:len(old)]==old and len(new)-len(old)<=1
        else:
            assert old==new,path
    for path,size in added.items():
        assert size and len(after[path])==(size+511)//512


def rehearsal(version=DRAINED):
    from check89_live import lab,chain
    from check_a011_source import drained_r12,mix_r12
    build={DRAINED:drained_r12,MIX:mix_r12}[version]
    if not __debug__:raise ValueError('checks required')
    js,app=chain(TRIALS[version][0])
    with (build('Route205Packet') as (_,files,raw),lab.hold(lab.STOCK,lab.MEDIA,js),
          lab.MEDIA.open('rb') as m,lab.STOCK.open('rb') as a):
        image=v.AppPartitionOverlay(m,a)
        sectors,proof=overlay(image,js,app,files,raw,version=version)
        assert proof['ram_trial']==version and proof['media_extents']==5
        sectors.clear()
        assert all(lab.file_hash(p)==pin for p,pin in js)
    assert not files
    return dict(layout=proof,unchanged_journals=len(js),installed=False,guest_started=False)


if __name__=='__main__':
    import sys
    if sys.argv[1:] not in ([],['--full-mix']):raise ValueError('isolated RAM extension only')
    print(json.dumps(rehearsal(MIX if sys.argv[1:] else DRAINED),indent=2))
