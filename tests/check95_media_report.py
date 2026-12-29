"""Compare .061 media experiment records only when the private guest has closed."""
import json
from hashlib import sha256

from check89_layout import MEDIA95,DMB95,av_order
from check95_loads import analyze,baseline,sequence
from check95_media import ROOT


def summary(q):
    s=q['screen']
    actions=q['steps'][7:11]
    return dict(track_sha256=q['track'],ready_s=s['ready_s'],boot_reads=q['steps'][0]['requests'],
                boot_fat_sectors=q['steps'][0]['fat'],calls=q['calls'],in_flight=q['in_flight'],
                transition_fat_sectors=sum(a['fat']for a in actions),
                transition_reads=sum(a['requests']for a in actions),
                mismatch=s['mismatch'],steps=[{k:v for k,v in r.items() if k!='tuners'}for r in s['steps']])


def comparison():
    if not __debug__:
        raise RuntimeError('verification required')
    a=baseline()
    b=analyze('5','e')
    assert b['track']=='2cf62f4b8da8bbf76babb35700e4a5176ff98f5d420dd21d454c702441481919'
    assert b['layout']['prefix']==av_order('media95')==sequence()
    assert b['layout']['proof']['result']==MEDIA95
    assert b['calls']==b['misses']==96 and not b['screen']['mismatch']
    assert [k['id']for k in a['steps'][0]['loads']]==[k['id']for k in b['steps'][0]['loads']]
    assert [k['id']for k in b['steps'][7]['loads']]==list(DMB95)
    assert all(s['changes'] and not s['same_frame_as_prior']for s in b['screen']['steps'])
    assert all(not t['present']for q in (a,b) for s in q['screen']['steps']for t in s['tuners'])
    original,trial=summary(a),summary(b)
    assert original['transition_fat_sectors']==3443 and not trial['transition_fat_sectors']
    old_still=round(sum(s['seconds']for s in original['steps'][6:10]),4)
    assert old_still>36
    for item in (original,trial):
        assert len(item['steps'])==12
    assert original['in_flight']==1 and trial['in_flight']==0
    return dict(profile='PC52 ready95',phone=False,rf=False,source='av95d',candidate='av95e',
                baseline_incomplete=True,original_still_min_s=old_still,layout=b['layout'],
                original=original,trial=trial,
                png={name:sha256((ROOT/'av95-5'/(name+'.png')).read_bytes()).hexdigest()
                     for name in ('dmb','fm1-back')})


if __name__=='__main__':
    print(json.dumps(comparison(),indent=2,allow_nan=False))
