"""Compare all saved FM/map frames independently against both frozen references."""
import json
from PIL import Image, ImageChops
from check92_report import read, menu, ROOT


def compare(tag):
    data = ROOT/tag
    candidate = read(data/'panel89.json')
    timeline = read(data/'time90.json')
    assert candidate['phase'] == 'end' and candidate['stop'] == 'guest_stopped'
    assert not any(candidate[k] for k in ('phone','physical','failed','marker','assisted'))
    assert candidate['settings']['before'] == candidate['settings']['after']
    assert not candidate['settings']['different'] and candidate['display_mode'] == 2
    steps = timeline['timeline']
    names = [s['name'] for s in steps]
    assert names == ['open-fm','station','navi-map','full-map','return-home','station-restored']
    initial = (steps[0]['tick'] - candidate['ready'])/32768
    comparisons = {}
    for reference in ('Time90Python','Time90Fast','Fault921'):
        prefix = 'alone89map'+reference
        base = menu(prefix)
        different = {}
        for name in ['late-initial', *names]:
            f = name+'.png'
            with Image.open(ROOT/prefix/f) as a, Image.open(data/f) as b:
                assert a.size == b.size == (800,480) and a.mode == b.mode == 'RGB'
                delta = ImageChops.difference(a,b)
                if delta.getbbox():
                    different[name] = dict(rect=delta.getbbox(),
                                           n=sum(v!=(0,0,0) for v in delta.get_flattened_data()))
        comparisons[reference] = dict(identical=not different, differences=different,
                                      navigation_ready_s=base['navigation_ready'],
                                      cpu_s=base['cpu_s'], elapsed_s=base['elapsed_s'])
    return dict(tag=tag, early=not candidate['late'] and initial < 16, initial_guest_s=round(initial,3),
                settings_changed=0, **timeline['boot'], cpu_s=timeline['cpu_s'],
                elapsed_s=steps[-1]['elapsed_s'], next_ms=[s['next_change_ms'] for s in steps[:-1]],
                confirmed_ms=[s['prior_input_to_confirm_ms'] for s in steps[1:]],
                comparison=comparisons,
                passed=not candidate['late'] and initial < 16 and comparisons['Time90Fast']['identical'])


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('checks required')
    print(json.dumps(compare('alone89mapWalk921'),indent=2))
