"""Read-only second A010 enhanced rollback. Keep the exact matched camera schedule."""
from hashlib import sha256
import json

from check98_repeat import DOC,RUN,ORDER,PRIOR,SEED,source,lab,stock,media

COLD='41b5268afd855d8866f1d07118299ec78de5700b742747f43cc6c92c8a1e267c'
KEY='Matched102A010UndoSecond26'


def snapshot():
    if not __debug__ or RUN.resolve()!=RUN or lab.disk_usage(lab.WORK).free<=14<<30:
        raise ValueError('checked local journals only')
    raw=(DOC/'rear101-restore-cold.json').read_bytes().replace(b'\r\n',b'\n')
    assert sha256(raw).hexdigest()==COLD
    current=json.loads(raw)
    assert current['physical'] is False
    raw=(DOC.parent/'oasis89/normal-enhanced.json').read_bytes().replace(b'\r\n',b'\n')
    assert sha256(raw).hexdigest()==PRIOR
    js,receipt=source('enhanced')
    assert 'synthetic_marker' not in receipt and js[0]==SEED and len(js)==7
    assert [h for p,h in js]==json.loads(raw)['pins'] and js[-1][1]==current['first_return']
    for phase in ORDER:
        path=RUN/phase/'writes.bin'
        assert path.resolve(strict=True)==path and lab.file_hash(path)==current[phase]['pin']
        js.append((path,current[phase]['pin']))
    assert len(js)==13 and json.loads((RUN/'restore-cold.json').read_bytes())==current
    cold=current['restore-cold']
    assert cold['cold_menu'] and not cold['marker'] and cold['overlay_sectors']==[0,0,899]
    assert cold['settings_count']==18 and cold['changed_from_user_snapshot']==['/drfish/ergpsres.log']
    assert cold['media']['extents']==8 and cold['media']==current['restore-applied']['media']
    files=stock()
    assert len(files)==cold['app_count']==119
    return js,files


def preflight():
    from check89_sync import MATCH96,contact
    from check89_live import chain
    from check94_camera import STEPS
    assert MATCH96[KEY]==('rollback102','original','26','path') and contact(KEY)==STEPS[0][1]
    js,app=chain('rollback102')
    observed=media(js,app)
    assert observed==json.loads((DOC/'rear101-restore-cold.json').read_bytes())['restore-cold']['media']
    return dict(physical=False,booted=False,journals=len(js),files=len(app),
                layout=observed,reference='Matched96A010UndoEnhanced26',key=KEY)


def compare(previous,latest):
    from check89_camera import complete
    assert previous['key']=='Matched96A010UndoEnhanced26' and latest['key']==KEY
    assert previous['profile']=='normalenhanced' and latest['profile']=='rollback102'
    assert previous['context']=='1c4e56bcc72a0852de46697c9f196a3c2c3c1b60011c59fce6c422e77c8f672e'
    assert previous['dispatcher']==latest['dispatcher'] and previous['files']==latest['files']==119
    assert [r[:2] for r in previous['inputs']]==[r[:2] for r in latest['inputs']]
    assert len(previous['runs'])==27 and len(latest['runs'])==8
    assert all(r['physical'] is False for r in (previous,latest))
    for r in (previous,latest):
        if r['full']:
            assert complete(r['full']) and r['full']['warning']+r['full']['guide']==23223
            assert r['record674']['sha256']==previous['record674']['sha256']
    comparable=previous['map_ready'] and latest['map_ready'] and all(
        previous['screens'][k]==latest['screens'][k] for k in ('consent','map'))
    def delta(name):
        a,b=previous[name],latest[name]
        if comparable and a and b and a['during'] and b['during']:
            return b['tick']-a['tick']
        return None
    return dict(comparable=comparable,first_delta_ticks=delta('first'),full_delta_ticks=delta('full'),
                first8=[r['first8'] for r in (previous,latest)],
                black_dma=[r['black_dma'] for r in (previous,latest)],
                returned=[r['returned'] for r in (previous,latest)])


def audit():
    from check96_matched import audit as matched
    info=preflight()
    old=json.loads((DOC/('rear96'+info['reference']+'.json')).read_bytes())
    latest=matched(KEY)
    assert latest['runs']==info['layout']['runs']
    return dict(physical=False,comparison=compare(old,latest),observation=latest)


if __name__=='__main__':
    import sys
    if not __debug__ or sys.argv[1:] not in ([],['audit']):
        raise ValueError('checked PC preflight or audit only')
    print(json.dumps(audit() if sys.argv[1:] else preflight(),indent=2,allow_nan=False))
