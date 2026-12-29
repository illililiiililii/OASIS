"""Audit a manual Windows BT reopen without counting it as USB reconnection."""
from itertools import groupby,pairwise
import json

from check95_hour import ROOT,WORK,read,totals,ledger,usage,evidence,verify_counts


def runs(data,field):
    return [(k,len(list(g))) for k,g in groupby(data,field)]


def report():
    if not __debug__:
        raise ValueError('checks required')
    lines=(ROOT/'live16.out').read_bytes().splitlines()
    start,end=[next(i for i,r in enumerate(lines) if r.startswith(b'live90 '+t+b' '))
               for t in (b'3900.0',b'4984.68')]
    assert lines[1]==b'prompt94 retry' and lines[:end].count(b'phone92 claimed')==1
    assert lines[start+1]==b'A2DP91 closed'
    first=lines.index(b'A2DP91 open',start)
    assert lines[first-1].startswith(b'live90 4658.35 ')
    events=[s for s in lines[start:end]if s.startswith((b'AA90 ',b'A2DP91 ',b'sink92 ',b'next-screen-ms '))]
    assert events==[b'A2DP91 closed',b'A2DP91 open',*[b'AA90 focus-granted 76628244 4729.805']*3,
                    b'sink92 checking',b'sink92 recovered',b'next-screen-ms 70',b'next-screen-ms 203',
                    b'next-screen-ms 241',b'AA90 focus-release 78346929 4945.661']
    data=ledger(16)
    p=read(ROOT,'meter16-4')
    a=read(WORK,'outputs16')
    windows=read(WORK,'windowStudy6')
    assert (len(a),len(p),len(windows))==(274,195,230)
    assert all(0<=y['begin']-x['end']<.05 for x,y in pairwise(a))
    assert all(0<y['wall']-x['wall']<2 for x,y in pairwise(p))
    assert all(r['android']['music_route']==['a2dp'] and r['e']==evidence(r)
               and r['boundary']==3 and r['auth']==1 and r['released']==r['closed']==0 for r in p)
    android=runs(p,lambda r:r['e'])
    assert android==[('inactive',10),('quiet',5),('concurrent',21),('inactive',11),
                     ('concurrent',137),('quiet',1),('inactive',10)]
    assert runs(p,lambda r:r['android']['focus']['media_focus'])==[(0,10),(1,175),(0,10)]
    assert runs(p,lambda r:r['touch'])==[(47,38),(50,8),(52,29),(60,120)]
    for r in a:
        verify_counts(r)
        row=data[r['t']]
        assert (row[2],row[4])==(r['touch'],r['lcd'])
        assert row[9:]==[1,1,1,0,0,216320,0,80,0] and r['ce']==0 and r['device']==r['bt_out']
    assert runs(a,lambda r:bool(r['bt']))==[(False,32),(True,25),(False,13),(True,161),(False,43)]
    trigger=json.loads((WORK/'trigger22.out').read_bytes())
    assert a[0]['begin']<trigger['start']/1000<trigger['answer']/1000<a[32]['begin']
    assert a[32]['bt_out']>0 and a[70]['bt_out']>0
    intervals=[dict(group=name,begin=x[0]['begin'],end=x[-1]['end'],samples=sum(r['n']for r in x),
                    **totals(x))for name,x in zip(('before','play','pause','resume','after'),
                    (a[:32],a[32:57],a[57:70],a[70:231],a[231:]),strict=True)]
    spacing=[list(map(float,s.split()[1:]))for s in lines[start:end] if s.startswith(b'spacing92 ')]
    assert len(spacing)>200 and all(s[1:3]==[1,0] and s[5]==4103.469 and s[8]==3483.97 for s in spacing)
    return dict(profile='PC52 bt-retry94',usb_reconnect=False,auth=1,release=0,bt_manual_reopen=1,
                automatic_sink_recovery=1,android=android,output=intervals,usage=usage(windows,data),
                first_paired_bounds_s=[round((a[32][k]-trigger['start']/1000),3)for k in ('begin','end')],
                pauses=1,touch=[47,50,52,60],next_lcd_ms=[70,203,241],
                resumed=usage([w for w in windows if a[70]['begin']<=w['wall']<=a[230]['end']],data),
                max_picture_ms=spacing[-1][5],max_lcd_ms=spacing[-1][8])


if __name__=='__main__':
    print(json.dumps(report(),indent=2,allow_nan=False))
