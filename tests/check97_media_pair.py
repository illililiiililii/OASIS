"""Paired A010 controls. Report the black interval separately from first-eight."""
import json
import re
from hashlib import sha256
from check96_acquisition import DOC, ROOT
from check96_matched import check_pair, MEDIA_CONTROL96


def read(path):
    return json.loads(path.read_bytes())


def metrics(key, log, copy):
    v = read(DOC/f'rear96{key}.json')
    assert v['key'] == key and v['map_ready'] and v['returned'] and not v['physical']
    assert v['files'] == 125 and v['profile'] == 'enhanced'
    folder = ROOT/('rear96'+key)/('compare89sync'+key)
    meta = folder/'input89.json'
    assert sha256(meta.read_bytes()).hexdigest() == v['context']
    if key == MEDIA_CONTROL96:
        check_pair(read(meta))
    trace, = read(DOC/('rear96-copy-'+copy+'.json'))
    return v, phases(v, folder, log, trace, True)


def phases(v, folder, log, trace, enhanced_home):
    key = v['key']
    assert trace['draw'] == sha256((folder/'draw89.json').read_bytes()).hexdigest()
    assert trace['verdict'] == v['first8'] and trace['full'] == v['full']['tick']
    assert v['full']['during'] and (v['full']['warning'],v['full']['guide']) == (8005,15218)
    raw = (ROOT/(log+'.out')).read_text(encoding='utf8')
    assert 'matched edges recorded '+key in raw
    assert not (ROOT/(log+'.err')).stat().st_size
    homes = [int(t) for t in re.findall(r'^home milestone (\d+) \(1, 0, 0\)',raw,re.M)]
    assert len(homes) == int(enhanced_home)
    ram = [(int(t),int(free)) for t,free in re.findall(r'^ram (\d+) \([^)]+\) (\d+)',raw,re.M)]
    rear, = [tick for op,goal,tick in v['inputs'] if op=='rear' and goal==26000000]
    clear, = [tick for op,goal,tick in v['inputs'] if op=='clear' and goal==27000000]
    before = [free for t,free in ram if rear-500000<=t<rear]
    during = [free for t,free in ram if rear<=t<clear]
    assert before and during and (not enhanced_home or homes[0] < rear)
    a,b = v['record674']['request_span']
    assert a <= b <= trace['full']
    return dict(home_enter=homes[0] if enhanced_home else None, before_R_free_bytes=before[-1],
                   minimum_sampled_free_bytes_during_R=min(during), dma=trace['first_dma'],
                   first_sector=a, last_sector=b, owner=trace['owner'], copy_start=trace['copy_start'],
                   copy_ticks=trace['copy_ticks'], after_last_sector=trace['full']-b,
                   first=v['first']['tick'], full=trace['full'], black_dma=v['black_dma'],
                   first8=v['first8'], host_s=v['full']['host_s'], thread_cpu_s=v['full']['cpu_s'])


def compare():
    if not __debug__:
        raise ValueError('verification required')
    old,a = metrics('Matched96A010Enhanced26','rear96matcheda010enhanced1','enhanced')
    new,b = metrics(MEDIA_CONTROL96,'rear96matcheda010media1','media')
    for key in ('dispatcher','runs','files'):
        assert old[key] == new[key]
    for key in ('sha256','length','observed_sectors'):
        assert old['record674'][key] == new['record674'][key]
    assert old['record674']['offset'] == 77448368 and new['record674']['offset'] == 94470
    assert old['screens'].keys() == new['screens'].keys()
    return dict(physical=False, original=a, media=b, ticks_per_second=32768,
                saved_s={k:round((a[k]-b[k])/32768,6) for k in
                         ('first_sector','last_sector','owner','copy_start','after_last_sector','first','full')},
                equal_screens={k:old['screens'][k]==new['screens'][k] for k in old['screens']})


if __name__ == '__main__':
    print(json.dumps(compare(),indent=2))
