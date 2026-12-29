"""Compare the original full PC50 trip and the synthetic CE media stream."""
from hashlib import sha256
import json
from statistics import median

from check89_closed import audit
from check89_extent import ROOT, OUT
from check89_rounds import compute


def read(name):
    return json.loads(name.read_bytes())


def menu(tag):
    directory = ROOT/tag
    r = read(directory/'panel89.json')
    t = read(directory/'time90.json')
    assert not any(r[k] for k in ('phone','physical','failed','marker','assisted'))
    assert r['settings']['before'] == r['settings']['after'] and not r['settings']['different']
    assert r['phase'] == 'end' and r['stop'] == 'guest_stopped' and r['display_mode'] == 2
    assert [s['name'] for s in t['timeline']] == [
        'open-fm','station','navi-map','full-map','return-home','station-restored']
    base = ROOT/'alone89mapTime90Fast'
    different = {}
    for name in ('late-initial', *(s['name'] for s in t['timeline'])):
        picture = name+'.png'
        if (base/picture).read_bytes() != (directory/picture).read_bytes():
            from PIL import Image, ImageChops
            with Image.open(base/picture) as a, Image.open(directory/picture) as b:
                delta = ImageChops.difference(a,b)
                different[picture] = (delta.getbbox(),sum(i!=(0,0,0) for i in delta.get_flattened_data()))
    if tag == 'alone89mapTime90Python':
        assert different == {'station.png':((321,16,323,17),2)}
    else:
        assert not different
    ticks = t['timeline'][0]['tick'] - r['ready']
    assert r['late'] and ticks >= 16*32768
    return dict(tag=tag, verdict='FAIL initial home deadline', checked_png=7, different=different, settings_diff=0,
                **t['boot'], cpu_s=t['cpu_s'], initial_guest_s=round(ticks/32768,4),
                elapsed_s=t['timeline'][-1]['elapsed_s'],
                next_screen_ms=[s['next_change_ms'] for s in t['timeline'][:-1]],
                confirmation_ms=[s['prior_input_to_confirm_ms'] for s in t['timeline'][1:]])


def stream(tag):
    data = (ROOT/tag/'closed89.json').read_bytes()
    record = json.loads(data)
    base = read(ROOT/'mtls89p901'/'closed89.json')
    assert record['tls'] and record['goodbye'] and record['exit_seen'] and record['restart']
    assert record['audio_sent'] == 66 and record['guide'] == 12 and record['pilot'] == base['pilot']
    assert record['video'] == record['frames'] == len(record['surfaces']) == len(record['ack']) == 42
    for field, name in (('ack','h264_sha256'),('surfaces','sha256')):
        assert [s[name] for s in record[field]] == [s[name] for s in base[field]]
    assert all(s['ok'] for s in record['surfaces'])
    report = audit(tag)
    assert report['digest'] == sha256(data).hexdigest()
    for name in ('bus','chain','gain','rounds','spans'):
        assert read(OUT / f'{tag}-{name}.json')
    stats = compute(record)['all']
    latency = [item['ack_ms'] for item in record['ack']]
    return dict(tag=tag,digest=report['digest'], elapsed_s=round(record['elapsed'],3),
                cpu_s=round(record['cpu_ns']/1e9,3), identical_au_and_surfaces=42,
                ack_ms_median=round(median(latency),3), ack_ms_max=max(latency),
                wave_bytes=record['wave_pcm'][0][1],aac=66,guidance=12,
                aac_total_ticks=stats['ticks']['total'],aac_guest_speed=stats['guest_wall_ratio'],
                host92=record.get('host92'))


def summary():
    sample = read(ROOT/'alone89mapSample921'/'sample92.json')
    assert sum(n for _,n in sample['top']) <= sample['samples']
    return dict(menu=[menu('alone89map'+s) for s in ('Time90Python','Time90Fast','Sample921','Fault921')],
                sample=dict(n=sample['samples'], top=sample['top'][:10]),
                threads=read(ROOT.parent/'astra92'/'cores92.json'),
                stream=[stream('mtls89p'+s) for s in ('901','92fault1')])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('checks required')
    print(json.dumps(summary(),indent=2))
