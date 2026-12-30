"""Account for PC55's failed initial Home match. Never report this run as passing."""
from hashlib import sha256
import json
from PIL import Image, ImageChops

from check99_route import audit, ROOT, PRIOR, TAG, NEXT, inspect
from check97_route_session import HEADER, USB, visible_hint


def report():
    if not __debug__:
        raise ValueError('full checks required')
    try:
        audit('1')
    except AssertionError as exc:
        assert exc.args == ('home',)
    else:
        raise ValueError('requires the original initial Home failure')
    previous = inspect()
    folder = ROOT/(TAG+'1')
    v = json.loads((folder/'closed89.json').read_bytes())
    clock = json.loads((folder/'clock89.json').read_bytes())
    assert clock['discovery'] and not clock['terminal_time_error']
    assert clock['elapsed_utc_ms'] == [[1290,2000]]
    assert sha256((folder/'stages64.bin').read_bytes()).hexdigest() == v['stage_sha']
    assert visible_hint((folder/'test.serial.log').read_bytes()) == [('map_return93',True),('map_return93',False)]
    assert v['renderer']['trial'] == NEXT[1] and v['renderer']['extra_sectors'] == 8
    nav = v['navi']
    assert nav['manual_key'] and not nav['map_button_returned'] and nav['same_session']
    events = nav['events']
    assert len(events) == 28 and events[-1]['focus'] == [1,2,1]
    assert all(a['tick']<b['tick'] for a,b in zip(events,events[1:]))
    rgb,changes = {},{}
    for event in events:
        name = event['name']
        file = 'nav-'+name+'.png'
        with Image.open(folder/file) as new, Image.open(ROOT/(PRIOR+'3')/file) as old:
            assert new.size == old.size == (800,480) and old.mode == new.mode == 'RGB'
            assert sha256(old.tobytes()).hexdigest() == previous['images'][name]
            assert sha256(HEADER+new.tobytes()).hexdigest() == event['image']
            rgb[name] = sha256(new.tobytes()).hexdigest()
            diff = ImageChops.difference(new,old)
            if diff.getbbox():
                changes[name] = list(diff.getbbox())
                if name == 'home':
                    assert sum(any(px) for px in diff.get_flattened_data()) == 46507
        if name.startswith('visit') or name=='missing-manual-key':
            assert event['focus']==[1,2] and event['video']==30 and event['parks']==1 and not event['returns']
    assert set(rgb) == set(previous['images'])
    assert changes == {'home':[424,96,776,259],'visit11-media':[547,360,746,380],
                       'visit12-media':[547,360,746,380]}
    assert rgb['visit11-media'] == rgb['visit12-media'] != USB
    assert rgb['visit6-media'] == rgb['visit16-media'] == USB
    return dict(passed=False,physical=False,synthetic=True,failed='initial Home RGB',
                changes_vs_pref973=changes,visits=nav['status_visits'],video=v['video'],
                ack=len(v['ack']),sent=v['audio_sent'],guide=v['guide'],clock=clock,
                manual=nav['manual_key'],automatic=nav['map_button_returned'],images=rgb)


if __name__ == '__main__':
    print(json.dumps(report(),indent=2))
