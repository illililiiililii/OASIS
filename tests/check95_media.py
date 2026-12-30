"""Do not equate completion of a MICOM input with a change of screen."""
from hashlib import sha256
from itertools import pairwise
import json

from PIL import Image
from check95_av import ROOT,STEPS,view,HEADER


BODIES={
    'home':'b0ec3a3040101a73bd578fe3493349b68393f28e1b7dd664bab36745e1b65c3e',
    'fm1':'e5435e66e4bd426936e1ac3f3725054874160536d054b89820cd200648190469',
    'fm2':'cf28a789784a94acc3fea587d40b4248aa6df703fbc8982e84949b1540267e87',
    'position':'3f83082d0a97487ca3afcbdb50d001f5e89f7c3ef1fdf2015077ee421d861e2b',
    'am':'2f15b52de184b91cf31e738c966cf71deee0b4e8a5ad4104bbc20dc862895f17',
    'dmb':'bece3d100f7dcab2a494fc65a9fe461efbb086d154c4f16b7982ed9e688eb136'
}
EXPECTED=('home','fm1','fm2','position','fm2','am','dmb','position','dmb','fm1','position','fm1')


def audit(number,stem,*,layers=False,guide='ready95'):
    if guide!='ready95' and (guide not in ('returned96','media96') or layers):
        raise ValueError('separate profiles required')
    if not __debug__ or not number.isdecimal() or not stem.isalpha():
        raise ValueError('measurements required')
    folder=ROOT/('av95-'+number)
    assert not (ROOT/('av95'+stem+'.err')).stat().st_size
    lines=(ROOT/('av95'+stem+'.out')).read_bytes().splitlines()
    if layers:
        evidence=json.loads((folder/'layers.json').read_bytes())
        assert tuple(evidence)==('am','dmb','position2','dmb-current','fm1-back')
        footer=[]
        for name,record in evidence.items():
            assert record['native_equals_reference'] is True and len(record['graphics'])==48
            footer.append(('layers95 {} {} {} {} {}'.format(
                name,record['key'],record['video_planes'],record['graphics'].count(0),
                record['background'] is not None)).encode('ascii'))
        assert lines[-len(footer):]==footer
        lines=lines[:-len(footer)]
    assert lines[1]==(b'prompt94 returned' if guide!='ready95' else b'prompt94 ready')
    assert lines[-1]==b'user power off volatile'
    assert not any(s.startswith((b'phone92',b'A2DP91'))for s in lines)
    counters=[list(map(float,s.split()[1:]))for s in lines if s.startswith(b'live90 ')]
    assert counters and all(r[10:14]==[0]*4 and not r[-1] for r in counters)
    src=json.loads((folder/'record.json').read_bytes())
    assert not src['phone'] and src['profile']=='PC52 '+guide
    rows=src['rows']
    assert [json.loads(s[14:])for s in lines if s.startswith(b'av95 observed ')]==rows
    assert all(r['after']==s['before']for r,s in pairwise(rows))
    result=[]
    for i,((name,key),expected,row) in enumerate(zip(STEPS,EXPECTED,rows,strict=True)):
        assert name==row['name'] and json.loads(json.dumps(key))==row['action']
        assert row['drained'][0]>=row['dispatched'][0] and row['elapsed']>=9
        assert row['after']['touches']==row['before']['touches']==7
        with Image.open(folder/(name+'.png')) as im:
            assert im.size==(800,480) and im.mode=='RGB'
            raw=HEADER+im.tobytes()
        assert sha256(raw).hexdigest()==row['frame'] and view(raw)==row['reference']
        assert sha256(raw[len(HEADER)+80*2400:]).hexdigest()==row['body']
        actual=next((k for k,v in BODIES.items() if v==row['body']),'unknown')
        if expected in ('am','fm1','fm2'):
            expected_station={'fm1':(129,94500),'fm2':(130,101100),'am':(113,999)}[expected]
            assert row['selected'] and (row['after']['band'],row['after']['khz'])==expected_station
        if expected=='dmb':
            assert not row['selected']
        if 'tuners' in row:
            assert len(row['tuners'])==2
            for t in row['tuners']:
                assert t['present'] is not t['signal']
        result.append(dict(step=name,expected=expected,actual=actual,changes=row['updates'],
                           ms_to_last_change=row['last_change'][0]if row['updates'] else None,
                           same_frame_as_prior=bool(i and row['frame']==rows[i-1]['frame']),
                           seconds=row['elapsed'],frame=row['frame'],tuners=row.get('tuners')))
    return dict(ready_s=src['ready_s'],mismatch=[r['step']for r in result if r['actual']!=r['expected']],
                steps=result)


def initial():
    r=audit('1','a')
    assert r['mismatch']==['dmb','position2','dmb-current','fm1-back','fm1-current']
    stuck=r['steps'][6:10]
    assert all(x['same_frame_as_prior'] and not x['changes'] for x in stuck)
    assert r['steps'][-1]['actual']=='dmb'
    r['still_min_s']=round(sum(x['seconds']for x in stuck),4)
    return r

def compare():
    a=initial()
    b=audit('2','b')
    assert a['mismatch']==b['mismatch']
    assert [x['actual']for x in a['steps']]==[x['actual']for x in b['steps']]
    assert all(not x['changes'] and x['same_frame_as_prior'] for x in b['steps'][6:10])
    b['still_min_s']=round(sum(x['seconds']for x in b['steps'][6:10]),4)
    t=b['steps'][6]['tuners']
    assert all(r['present'] and not r['signal'] and r['reads'] and r['writes'] for r in t)
    assert t[1]['requests'] and all(s['tuners']==t for s in b['steps'][6:])
    return dict(fixed=False,phone=False,source='PC52 ready95',tuner_removed=a,rf_off=b)


if __name__=='__main__':
    print(json.dumps(compare(),indent=2,allow_nan=False))
