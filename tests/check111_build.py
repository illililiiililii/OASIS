"""Build an isolated enhanced UI image without changing mapped bytes or media layout."""
import json,sys
from hashlib import sha256
import pefile
from check108_profile import build_profile,EXPECTED


def trial(profile):
    assert profile in (59,60,61)
    native=build_profile(profile)
    assert len(native)%512==0 and len(native)<=6209536, len(native)
    padded=native+bytes(6209536-len(native))
    with pefile.PE(data=native,fast_load=True) as a,pefile.PE(data=padded,fast_load=True) as b:
        assert not a.get_overlay() and not a.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
        assert a.OPTIONAL_HEADER.FileAlignment==512 and a.get_memory_mapped_image()==b.get_memory_mapped_image()
    return padded,dict(profile=profile,size=len(native),raw=sha256(native).hexdigest(),
                       paired=sha256(padded).hexdigest())


from check89_renderer import CONTROLS


def prepare():
    data,report=trial(60)
    assert report['paired']==CONTROLS[1] and report['size']==6204928
    assert report['raw']=='d2fc528f283b4c5416dab0c622c4462315e80efac3c875445c0c9bb9be7a1008'
    with CONTROLS[0].open('xb') as f:
        f.write(data)
    assert CONTROLS[0].read_bytes()==data
    return report


if __name__=='__main__':
    if not __debug__:raise RuntimeError('checks required')
    for p in sys.argv[1:]:
        if p=='prepare':
            print(json.dumps(prepare()),flush=True)
        elif p=='prior':
            assert sha256(build_profile(58)).hexdigest()==EXPECTED['raw']
            print('original PC58 matches',flush=True)
        else:
            print(json.dumps(trial(int(p))[1]),flush=True)
