"""Check PC50 ARM work counts and all seven lcd reference frames separately."""
from hashlib import sha256
import json

from check95_blocks import CLOCK,PIN,WORK
from check92_thunk_report import panels,audit,STEPS


def report():
    if not __debug__:
        raise ValueError('checks required')
    folder=WORK/'panel18'
    raw=(folder/'blocks95.json').read_bytes()
    source=json.loads(raw)
    trial=audit('18')
    assert source['engine']=='installed' and source['clock']==CLOCK and source['probe']==PIN
    assert source['steps']==list(STEPS) and source['source']==trial['source']
    control=trial['runs'][4]
    assert control['button']=='current-av' and control['before']==control['after']==dict(band=129,frequency_khz=94500)
    checks=panels(audit('2'),trial)
    assert json.loads((folder/'current92.json').read_bytes())==dict(
        edition='bt-guide',button='current-av',before=control['before'],after=control['after'],
        **json.loads(json.dumps(checks)))
    data=dict(probe=PIN,clock=CLOCK,source=sha256(raw).hexdigest(),lcd=checks)
    for stage in ('boot','menus'):
        stats=source[stage]
        n=stats['total']
        assert 10<stats['distinct']<2**19 and n['visits']>n['loops']>=0
        fields={}
        for key,rows in stats['top'].items():
            assert len(rows)==len({(r['pc'],r['size']) for r in rows})==10
            assert [r[key] for r in rows]==sorted((r[key] for r in rows),reverse=True)
            assert all(0<=r['loops']<=r['visits'] and r['units']==r['visits']*(r['size']//4) for r in rows)
            for row in rows:
                address=(row['pc'],row['size'])
                assert fields.setdefault(address,row)==row
            assert sum(r[key] for r in rows)<=n[key]
        def share(name):
            return round(100*sum(r[name] for r in stats['top'][name])/n[name],4)
        data[stage]=dict(total=n,distinct=stats['distinct'],top10_visits_pct=share('visits'),
                         top10_units_pct=share('units'),same_as_previous_pct=round(100*n['loops']/n['visits'],4),
                         by_units=stats['top']['units'],by_visits=stats['top']['visits'])
    return data


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
