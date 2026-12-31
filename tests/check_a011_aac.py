"""Run the exact pinned APP AAC decoder alongside the strict ARM test receiver."""
import json
from check172_build import DIR
from hashlib import sha256
from unittest.mock import patch

import check189_session as worker
from check205_arm import candidate,checked
from check_a011_pair import checksum,NEW,AAC,SYMBOLS,interface,app_files,read,PREFIX
from check_a011_readback import record,folder,R3,R4,R6,R12


def payload(version=R4):
    if not __debug__ or version not in (R3,R4,R6,R12):
        raise ValueError('fixed AAC comparison only')
    item=record('enhanced',version)
    source=folder('enhanced',version)
    assert source.resolve(strict=True)==source
    pair=read(source/'USB/GD13MY',tuple(item['archive']))
    files={k.casefold():v for k,v in app_files(*pair)}
    raw=files[AAC]
    assert checksum(raw)==item['files'][AAC]==record('base',version)['files'][AAC]==NEW
    assert checksum(files[PREFIX+'i30sf9.dll'])==worker.DYNAMIC[worker.DEC]
    interface(raw,SYMBOLS['i30lc50.dll'])
    return raw


def compare(allocations,dll,creds,ctx,*,version=R4):
    raw=payload(version)
    original=worker.mount_audio
    old,=[digest for path,digest in worker.DYNAMIC.items() if path.name=='i30lc50.dll']
    assert old!=NEW
    resources=[]
    def execute(mount):
        seen=[]
        def bind(g):
            mount(g)
            seen.append(g)
        with patch.object(worker,'mount_audio',bind):
            report=worker.session(dll,creds,ctx)
        assert allocations=={(4,15972)}
        assert len(seen)==len(report)==3
        for g,row in zip(seen,report.values(),strict=True):
            assert len(g.accepted)==row['accepted'] and g.video_acks==row['acks']==12
            assert all(len(data)==3840 for data in g.accepted)
            assert g.authenticated and g.exited and not (g.allocations or g.handles or
                    g.wave_opened or g.wave_slots or g.signals189 or g.pipes or g.transfers)
            row['pcm_sha256']=[sha256(data).hexdigest() for data in g.accepted]
            row['frames_sha256']=sha256(repr(g.checks).encode()).hexdigest()
        resources.append([dict(image=g.lc.image,static=g.lc.static,high=g.lc.high) for g in seen])
        return report
    def current(g):
        assert g.prepared and checksum(raw)==NEW
        g.lc=worker.mix.Library.__new__(worker.mix.Library)
        path=DIR/'i30lc50.dll'
        assert path.resolve(strict=True)==path and path.read_bytes()==raw
        g.lc.bind(path,g.cpu)
        assert path.read_bytes()==raw
        g.audio_entry=g.lc.sym['entry50']-g.base
        assert g.run(g.audio_entry,(g.lc.base,1,0))==1
    prior=execute(original)
    actual=execute(current)
    assert prior==actual
    return dict(reference=old,decoder=NEW,match=True,profile=version,paths=actual,resources=resources)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('checked execution required')
    from check_a011_source import pinned_r4
    with pinned_r4():
        print(json.dumps(candidate(lambda *a:checked(compare,*a)),indent=2,allow_nan=False))
