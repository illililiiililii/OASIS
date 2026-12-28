"""Report bounds from unmodified 20-second progress records, not nominal clock rates."""
from hashlib import sha256
import json
from math import floor,ceil
from pathlib import Path
import sys


def bracket(samples,lo=256,hi=1536):
    if len(samples)<3 or not 0<lo<hi:raise ValueError('invalid interval')
    data=[(s['usb_read10_commands'],s['guest_ticks'],s['at'],s['block_clock']) for s in samples]
    for a,b in zip(data,data[1:]):
        if not (a[0]<=b[0] and a[1]<=b[1] and 0<b[2]-a[2]<30 and a[3]==b[3]=='native'):
            raise ValueError('discontinuous progress record')
    def pair(n):
        for a,b in zip(data,data[1:]):
            if a[0]<n<=b[0]:return a,b
        raise ValueError('milestone not observed')
    a,b=pair(lo)
    c,d=pair(hi)
    gt0,gt1=c[1]-b[1],d[1]-a[1]
    dt0,dt1=c[2]-b[2],d[2]-a[2]
    if gt0<=0 or dt0<=0:raise ValueError('overlapping observation windows')
    return dict(first=[a[0],b[0]],last=[c[0],d[0]],delta=hi-lo,
                wall_ms=[floor(1000*dt0),ceil(1000*dt1)],ticks=[gt0,gt1],
                guest_per_mille=[floor(1000*gt0/32768/dt1),ceil(1000*gt1/32768/dt0)])


def record(folder,pin=None):
    p=folder/'progress.jsonl'
    f=folder/'report.json'
    if any(k.resolve()!=k for k in (p,f)):raise ValueError('untrusted progress path')
    raw=p.read_bytes()
    doc=f.read_bytes()
    report=json.loads(doc)
    assert report['timer']==dict(block_clock='native',timer_hz=32768,virtual_units_per_second=4500000)
    assert report['write_scope']=='volatile'
    if pin:
        assert sha256(doc).hexdigest()==pin and report['stop']=='time_limit'
        assert not report['requested_stage_passed']
    else:
        assert report['requested_stage_passed'] and report['stop']=='guest_stopped'
    return dict(samples=sha256(raw).hexdigest(),proof=sha256(doc).hexdigest(),
                span=bracket([json.loads(r) for r in raw.splitlines()])),report['usb_storage']


def run(tag):
    if not __debug__ or tag not in ('slim','select','first'):raise ValueError('private trials only')
    from check89_window_oem import HOME,BASELINE,SLIM
    from oasis88_package import DOC
    def path(side):
        folder='select' if tag=='first' and side=='A' else tag
        return HOME/('enhanced89'+folder+side)/'install-prepared'
    old,usb=record(path('A'),SLIM if tag=='slim' else BASELINE)
    new,win=record(path('W'))
    ref=win['window89']['reference']
    assert ref['at']==usb['scsi']['28'] and ref['ranges']==128
    assert ref['complete']==(127 if tag=='slim' else 128)
    assert ref['last_seen']==usb['recent_block_transfers'][-1]['data_sent']
    assert win['window89']['n'] and win['window89']['total']
    result=dict(profile=tag,old=old,new=new,usb=win['window89'],controlled_host_load=False)
    dst=DOC/'oasis89'/('transport-'+tag+'.json')
    data=(json.dumps(result,indent=2)+'\n').encode()
    if dst.exists():assert dst.read_bytes()==data
    else:
        with dst.open('xb') as f:f.write(data)
    print(old['span'],new['span'],ref)


if __name__=='__main__':run(*sys.argv[1:])
