"""Local emulator probe only. Never a package or a replacement for the OEM install test."""
from pathlib import Path
from hashlib import sha256
from pyfatfs.PyFatFS import PyFatFS
from audit_gd13my_oem_app import fat32_inventory, verify_allocation

WORK = Path('D:/GD13MY-Dev-Interim/Workspace')
SOURCE = WORK/'rc5/candidate.img'
DEST = WORK/'accel9/loader-only2.img'
BASE = WORK/'accel9-ce/probe2'
PINS = {'i30aa.exe':'1a5f2c63be110a3533b1b969170c64900a24135de7567ff46f8170967b035d8d',
        'i30ff9.dll':'6995a7877dd1af70b661ca27ebaebe9734ca9593e43c51e03eee2f9642dbdfce'}


def inventory(path):
    volume = path.read_bytes()[1048576:]
    meta = fat32_inventory(volume,2048)
    assert meta['fats_equal']
    with PyFatFS(str(path),offset=1048576,read_only=True) as fs:
        paths = list(fs.walk.files('/'))
        verify_allocation(fs,paths,meta['data_clusters'])
        return {p.casefold():sha256(fs.readbytes(p)).hexdigest() for p in paths}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--scalar', action='store_true')
    if parser.parse_args().scalar:
        DEST = WORK/'accel9/loader-only3.img'
        BASE = WORK/'accel9-ce/probe3'
        PINS = {'i30aa.exe':'51b1f57e25f8f07e8354124a8cb59a25ec090ff82164925a59431279fccd2bae',
                'i30sf9.dll':'7195abcaf2ba82e7b1680b2d8632a4a02cdf8b1d67ad112231633bc3ae2fade0'}
    if not __debug__ or DEST.parent.resolve()!=DEST.parent:
        raise ValueError('Use the isolated scratch folder with assertions enabled')
    data = SOURCE.read_bytes()
    assert sha256(data).hexdigest() == '65133ab6bca9e79794194a72c58d3ba59d86897538ec87db8b71ae9634885c29'
    expected = inventory(SOURCE)
    assert len(expected)==123
    with DEST.open('xb') as f:
        f.write(data)
    with PyFatFS(str(DEST),offset=1048576,preserve_case=True) as fs:
        for name,pin in PINS.items():
            path = '/Application/NAVI/'+name
            blob = (BASE/name).read_bytes()
            assert sha256(blob).hexdigest()==pin
            expected[path.casefold()]=pin
            if fs.exists(path):
                fs.remove(path)
            fs.writebytes(path,blob)
    assert len(expected)==124 and inventory(DEST)==expected
    print(sha256(DEST.read_bytes()).hexdigest())
