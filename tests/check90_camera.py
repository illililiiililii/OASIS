"""Compare actual first video and complete OEM overlay after normal-menu rollback."""
from check89_cameramatrix import checked_observation, observation, ROOT, OUT
from hashlib import sha256
import json

TAG = 'compare89syncFirstRestore90'


def fixture(tag):
    return json.loads((ROOT/tag/'input89.json').read_bytes())


def compare():
    if not __debug__:
        raise ValueError('checks required')
    ref = observation('FirstUndo')
    alt = checked_observation('FirstUndo',TAG)
    before, after = fixture(ref['tag']), fixture(alt['tag'])
    assert all(before[key]==after[key] for key in ('pins','profile','files','preference','at','dispatcher'))
    assert before['runs']==after['layout_proof']['before']
    for key in ('files','player','preference','map_returned'):
        assert ref[key]==alt[key]
    for k in ('consent','map','back'):
        assert ref['images'][k] == alt['images'][k]
    result = {}
    for data in (ref,alt):
        r = json.loads((OUT/(data['tag']+'.json')).read_bytes())
        assert r['full']['warning']==8005 and r['full']['guide']==15218 and r['full']['count_match']
        assert r['first_image']['tick']<=r['full']['tick']==data['full']
        result[data['tag']] = dict(runs=data['breaks']+1, first8=data['first8'],fat=data['fat_reads'],
            loading_ticks=data['read'],first_image=r['first_image'],first_number=r['first_number'],
            complete=r['full'],full_s=round(data['full']/32768,5),
            first_s=round(r['first_image']['tick']/32768,5),screenshots=data['images'])
    early = ROOT/'compare89syncRestore90'
    serial = (early/'uart.bin').read_bytes()
    assert not (early/'completion89.json').exists() and b'Showing NAVI AGREE BUTTON' in serial
    assert b'Complete Register process -- PATH_Navi in CStateRun' not in serial
    assert b'Complete register process  Navi' not in serial
    result[early.name]=dict(verdict='FAILED before R: no navigation registration at fixed consent',
                            serial_sha256=sha256(serial).hexdigest())
    return result


if __name__ == '__main__':
    print(json.dumps(compare(),indent=2))
