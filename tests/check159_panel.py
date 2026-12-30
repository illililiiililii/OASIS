"""One continuous 680ms prompt, external media and PC63 settings. No physical phone."""
from hashlib import sha256
import json
import sys
from check108_route import ParkPeer
from check150_burst import Last
from check142_panel import ROOT, renderer, Panel, main
from check136_profiles import PANEL159, variant


class LongPark(ParkPeer, Last):
    """Preserve the explicit focus loss and all twelve long-test credits."""


def run(n):
    tag = PANEL159 + n
    if not __debug__ or variant(tag) != ('View', 'slice154') or (ROOT/tag).exists():
        raise ValueError('fresh isolated PC63 session only')
    target, digest, _ = renderer.FRESH
    assert sha256(target.read_bytes()).hexdigest() == digest
    main(tag, 'retire', 'stages', guest=Panel, home=True, renderer=63)


def audit(n):
    from check114_audit import compare
    from check150_audit import ordered, passed
    from check136_profiles import PANEL145
    tag = PANEL159 + n
    if not __debug__ or variant(tag) != ('View', 'slice154'):
        raise ValueError('checked panel trials only')
    view = compare(n, panel=True, ten=True, long=True)
    assert view['views'] == 23 and view['via_touch'] and view['matched_video_frames'] == 42
    folder = ROOT/tag
    timing = ordered(n, 'View', folder, view['audio'])
    data = json.loads((folder/'closed89.json').read_bytes())
    clicks = json.loads((ROOT/(PANEL145+'1')/'closed89.json').read_bytes())['navi']['events']
    assert [e['name'] for e in data['navi']['events']] == [e['name'] for e in clicks]
    video = [t for t, op, ch, code, _ in data['ledger'] if (op,ch,code)==('rx',3,0x8004)]
    assert len(video) == 42 and not view['automatic_resume_confirmed']
    def gap(samples):
        return round(max(b-a for a,b in zip(samples,samples[1:]))*1000/32768, 3)
    return dict(**view, measurements=timing, before_ms=gap(video[:30]), after_ms=gap(video[30:]),
                parked_ms=round((video[30]-video[29])*1000/32768, 3), passed=passed(timing))


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('run', 'audit'):
        raise ValueError('explicit run or audit and number only')
    if sys.argv[1] == 'run':
        run(sys.argv[2])
    else:
        print(json.dumps(audit(sys.argv[2]), indent=2))
