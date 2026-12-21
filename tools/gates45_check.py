"""Offline consistency audit for copied evidence. Never touches a unit or authorizes installation."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from gates43_results import summarize

BASE=Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration/oasis45'
PIN='1e3ca83628c7d986ab39da52f84c933e55ecff63c2322bd70ae8934010c33c40'
PHASE={'install-pre':'stock_app','install-post':'a009_app',
       'return-pre':'a009_app','return-post':'stock_app'}


def baseline():
    data=(BASE/'inventory.json').read_bytes()
    if sha256(data).hexdigest()!=PIN:raise ValueError('inventory pin')
    return json.loads(data)


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate field')
        d[k]=v
    return d


def compare(phase,log,observation):
    if not __debug__:raise ValueError()
    if phase not in PHASE:raise ValueError('unknown phase')
    report=summarize(log)
    assert report['tool']=='gate0_probe' and report['status']=='OK'
    raw=log.read_bytes()
    assert report['sha256']==sha256(raw).hexdigest()
    obs=json.loads(observation.read_bytes(),object_pairs_hook=unique)
    assert set(obs)=={'phase','log_sha256','model','marker','update_state','shared_and_model','boot'}
    assert obs['phase']==phase and obs['log_sha256']==report['sha256']
    assert obs['model']=='GD13MY.KOR.SOP.00.061'
    assert obs['marker']=='absent' and obs['update_state']=='normal'
    assert obs['boot']=='cold_without_update_media'
    ref=baseline()[PHASE[phase]]
    other={k:v for k,v in ref.items() if not k.startswith('/application/')}
    assert len(other)==8 and obs['shared_and_model']==other
    lines=raw.decode('ascii').splitlines()
    assert not any(row.startswith(('UNREAD ','FAIL ')) for row in lines)
    for part,reserve in [('DiskA',32),('DiskA3',8)]:
        line,=[r for r in lines if r.startswith('VOLUME \\'+part+'\\ ')]
        space,=re.findall(r' available=(\d+) ',line)
        assert int(space)>=reserve*1024*1024
    scanned={}
    for row in lines:
        if not row.startswith('APP '):continue
        key,size,h=re.fullmatch(r'APP \\DiskA(\\Application\\[^ ]+) size=(\d+) sha256=([0-9a-f]{64})',row).groups()
        key=key.replace('\\','/').casefold()
        if key in scanned or '%' in key:raise ValueError('duplicate or unexpected name')
        scanned[key]=dict(bytes=int(size),sha256=h)
    assert sum(x['bytes'] for x in scanned.values())==report['app']['bytes']
    if {**other,**scanned}!=ref:
        raise ValueError('APP missing, unexpected or changed. Preserve evidence. No retries.')
    return dict(phase=phase,checked=len(ref),marker='operator observation only',
                consistency='match',installation='HOLD')


if __name__=='__main__':
    try:
        phase,log,record=sys.argv[1:]
        print(json.dumps(compare(phase,Path(log),Path(record))))
    except (OSError,AssertionError,KeyError,ValueError,TypeError,AttributeError,IndexError):
        raise SystemExit('HOLD: evidence missing, inconsistent or unsafe. Do not attach update media.')
