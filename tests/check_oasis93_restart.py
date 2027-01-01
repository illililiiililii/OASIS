"""Exercise the actual staged ARM AAC DLL at clean media stop and rejoin boundaries."""
from hashlib import sha256
import json

from check172_pcm import ASC,clips,DIR,Library
from check_oasis93_side import app_files,read
from check_oasis93_stage import HOME,PINS,receipt,digest
from check_a011_pair import AAC,NEW,PREFIX


def verify():
    root=HOME.parents[1]/'OASIS93_FIELD_PC-HOLD/01_개선형_R15'
    if not __debug__ or root.resolve(strict=True)!=root:
        raise ValueError('fixed isolated R15 PC copies only')
    assert digest(root/'installed.json')==receipt()['pins'][1]
    app=read(root/'USB/GD13MY',PINS[0])
    files={p.casefold():data for p,data in app_files(*app)}
    assert len(files)==18 and sha256(files[AAC]).hexdigest()==NEW
    path=DIR/'i30lc50.dll'
    assert path.read_bytes()==files[AAC]
    assert sha256(files[PREFIX+'i30sf9.dll']).hexdigest()=='7195abcaf2ba82e7b1680b2d8632a4a02cdf8b1d67ad112231633bc3ae2fade0'
    tracks=[clips(36),clips(37)]
    dec=Library(path)
    def end():
        assert dec.stop()==dec.stop()==0 and dec.call('used')==0
    def start():
        assert dec.start(ASC)==0
    refs=[]
    for track in tracks:
        start()
        refs.append([dec.decode(f,True) for f in track])
        end()
    assert len(refs[0])==len(refs[1])==33 and refs[0]!=refs[1]
    bound=dec.high
    cases=[]
    for idx in (0,1):
        for pos in (0,1,3,4,11,16,31,32,33):
            start()
            first=[dec.decode(f,True) for f in tracks[idx][:pos]]
            assert first==refs[idx][:pos]
            end()
            start()
            second=[dec.decode(f,True) for f in tracks[1-idx]]
            assert second==refs[1-idx]
            end()
            assert dec.high==bound
            cases.append(dict(source=idx,cut=pos,rejoined=len(second),bytes_live=dec.call('used')))
    dec.detach()
    assert not dec.reserved and not dec.committed
    return dict(physical=False,release=False,scope='R15 ARM decoder only; synthetic ADTS; no receiver or speakers',
                aac=NEW,pcm_sha256=[sha256(b''.join(row)).hexdigest() for row in refs],
                cases=cases,matched_frames=sum(c['cut']+c['rejoined'] for c in cases),
                peak_committed=bound,peak_heap=dec.peak,image=dec.image,
                mapped=dec.static,freed_on_detach=True)


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
