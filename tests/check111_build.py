"""Build an isolated enhanced UI image without changing mapped bytes or media layout."""
import json,sys
from hashlib import sha256
import pefile
from check108_profile import build_profile,EXPECTED


def trial(profile):
    assert profile in (59,60,61,62,63,64,65)
    native=build_profile(profile)
    assert len(native)%512==0 and len(native)<=6209536, len(native)
    padded=native+bytes(6209536-len(native))
    with pefile.PE(data=native,fast_load=True) as a,pefile.PE(data=padded,fast_load=True) as b:
        assert not a.get_overlay() and not a.OPTIONAL_HEADER.DATA_DIRECTORY[4].Size
        assert a.OPTIONAL_HEADER.FileAlignment==512 and a.get_memory_mapped_image()==b.get_memory_mapped_image()
    return padded,dict(profile=profile,size=len(native),raw=sha256(native).hexdigest(),
                       paired=sha256(padded).hexdigest())


from check89_renderer import CONTROLS,RETIRED,FRESH,FOOTER


def prepare(profile=60):
    target,size,raw={
        60:(CONTROLS,6204928,'d2fc528f283b4c5416dab0c622c4462315e80efac3c875445c0c9bb9be7a1008'),
        62:(RETIRED,6205440,'7085f469360f345e90d35318297726b80fc258e06dac2d1cdc59f8187f4d77a0'),
        64:(FOOTER,6205952,'a89b543d6bd077a197dfa5cb1d70494de752076f1950e40b960b516ff93bb058'),
        63:(FRESH,6205440,'3550cb15141b6b16e1e0320b2c6820a1cec80ef0a1b75123de01b2a05e3ba74b'),
    }[profile]
    data,report=trial(profile)
    assert report['paired']==target[1] and report['size']==size and report['raw']==raw
    with target[0].open('xb') as f:
        f.write(data)
    assert target[0].read_bytes()==data
    return report


if __name__=='__main__':
    if not __debug__:raise RuntimeError('checks required')
    for p in sys.argv[1:]:
        if p=='prepare64':
            print(json.dumps(prepare(64)),flush=True)
        elif p=='prepare63':
            print(json.dumps(prepare(63)),flush=True)
        elif p=='prepare62':
            print(json.dumps(prepare(62)),flush=True)
        elif p=='prepare':
            print(json.dumps(prepare()),flush=True)
        elif p=='prior':
            assert sha256(build_profile(58)).hexdigest()==EXPECTED['raw']
            print('original PC58 matches',flush=True)
        else:
            print(json.dumps(trial(int(p))[1]),flush=True)
