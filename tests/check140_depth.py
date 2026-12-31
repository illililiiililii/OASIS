"""Preserve the 2 KiB pressure test and observe all owned headers in the deeper candidates."""
from check100_matrix import DOC,REFERENCE,sha256
import json
import sys
from check97_both import AHEAD,PAIR,DRAIN,BOTH,trial,AudioPreemption
from check96_start import FIELDS,validate


def one(arm,slots,wake,kind,amount,*,video=False,boundary=False,long=False,slice154=False):
    if not __debug__ or slots not in (4,9,10):raise ValueError('fixed test depths only')
    assert kind in ('REJECT94','HOLD95')
    args=[AHEAD,PAIR,DRAIN,BOTH,'-DTRACE_BUSY96',f'-DDEPTH140={slots}',f'-D{kind}={amount}']
    if slots>4:
        args.extend(('-DOASIS_RETIRE100','-DOASIS_FUSION58','-DOASIS_CLOSED117','-DOASIS_DEEP121',
                     '-DOASIS_QUEUE132','-DOASIS_SERIAL128','-DOASIS_COMMIT123',
                     '-DOASIS_PRIME125','-DOASIS_REFILL120','-DOASIS_OPEN87',
                     '-DOASIS_LATE71','-DOASIS_RESUME61','-DOASIS_PEER70',
                     '-DOASIS_GUIDE60','-DI30_RUNTIME_ACCELERATION','-DI30_VID1_STREAM23'))
        if slots==9:args.append('-DOASIS_NINE135')
    if boundary:
        if slots!=10:raise ValueError('private ten-slot boundary comparison only')
        args.append('-DOASIS_BOUNDARY151')
    if long:
        if not boundary:raise ValueError('long prompt requires boundary protection')
        args.append('-DOASIS_LONG152')
    if slice154:
        if not long:raise ValueError('slice requires long guidance')
        args.append('-DOASIS_SLICE154')
    if video=='finite164':
        assert (slots,wake,kind,slice154)==(10,48,'REJECT94',True) and amount in (20,21,22)
        args.extend(('-DFRESH100','-DVIDEO101','-DFINITE164'))
    elif video in ('persistent163','exhaust011'):
        assert (slots,wake,kind,amount,slice154)==(10,48,'REJECT94',99,True)
        args.extend(('-DFRESH100','-DVIDEO101','-DPERSIST163'))
        if video=='exhaust011':args.append('-DEXHAUST011')
    elif video:
        assert slots>4 and kind=='REJECT94' and amount==5 and wake==48
        args.extend(('-DFRESH100','-DVIDEO101'))
    raw=trial(arm,wake,*args)
    if video in ('persistent163','finite164','exhaust011'):
        follow=raw[-8:]
        raw=raw[:-8]
    offset=23+2*slots
    assert len(raw)==offset+15
    first,second,remaining=raw[offset],raw[-2],raw[-1]
    assert second<=first and raw[offset+1:-2]==(0,)*12
    hold=amount if kind=='HOLD95' else 0
    if slots==4:validate(raw[:31],wake,hold)
    row=dict(zip(FIELDS,raw[:15],strict=True))
    wall,now,due,used,depth,writes,cursor,end=raw[15:23]
    flags=raw[23:23+slots]
    releases=raw[23+slots:offset]
    assert not row['sample_errors'] and not row['driver_full'] and row['peak']==8
    assert 1<=row['per_poll']<=2 and 1<=row['max_calls']<=21
    assert row['max_ms']<=84+wake-4 and row['wait_ms']%wake==0
    assert wall==500+now and used==3840 and depth==8 and due>0 and writes>=11
    assert cursor==writes%slots and max(releases)==end and end>=500+writes*20+hold
    assert all(flag==(18 if done>wall else 3) for flag,done in zip(flags,releases,strict=True))
    # HOLD95 delays write 11 and later. Deeper rings retain earlier history too.
    for i in range(slots):
        seq=writes-slots+1+i
        assert releases[(cursor+i)%slots]==end-20*(writes-seq)-(hold if seq<=10 else 0)
    full=row['accepted']==40
    if full:assert raw[:3]==(40,40,128) and row['remaining']==0
    else:assert row['accepted']-row['credits']==8 and row['remaining']==16384 and row['blocks']<128
    if kind=='REJECT94':assert remaining<amount
    else:assert not remaining
    return dict(**({'second_fault':list(follow)} if video in ('persistent163','finite164','exhaust011') else {}),
                wake=wake,kind=kind,amount=amount,slots=slots,full=full,counts=list(raw[:15]),
                first=list(raw[15:offset]),returned=first,second=second,unspent=remaining)


def run(slots,*,boundary=False,long=False,slice154=False):
    arm=AudioPreemption()
    baseline=(DOC/'both97.json').read_bytes().replace(b'\r\n',b'\n')
    assert sha256(baseline).hexdigest()==REFERENCE
    rows=json.loads(baseline)['cases']
    assert len(rows)==len({(r['wake'],r['kind'],r['amount']) for r in rows})==36
    data=[]
    for r in sorted(rows,key=lambda x:(x['kind']!='REJECT94',-x['amount'])):
        item=one(arm,slots,r['wake'],r['kind'],r['amount'],boundary=boundary,long=long,slice154=slice154)
        if slots==4:
            assert all(item[k]==r[k] for k in ('counts','returned','second'))
        data.append(item)
    return dict(physical=False,synthetic=True,slots=slots,complete=sum(t['full'] for t in data),cases=data)


def compare(groups):
    if not __debug__:raise ValueError('checks required')
    result=dict(physical=False,synthetic=True,reference=REFERENCE,packet_bytes=2048,
                slots={},video_recovery=[],decoder='stub')
    assert [group['slots'] for group in groups]==[4,9,10]
    baseline=(DOC/'both97.json').read_bytes().replace(b'\r\n',b'\n')
    assert sha256(baseline).hexdigest()==REFERENCE
    rows=sorted(json.loads(baseline)['cases'],key=lambda x:(x['kind']!='REJECT94',-x['amount']))
    assert len(rows)==36
    for group in groups:
        depth=group['slots']
        cases=group['cases']
        for r,t in zip(rows,cases,strict=True):
            assert all(r[k]==t[k] for k in ('wake','kind','amount','returned','second'))
            assert t['slots']==depth and r['counts'][:6]==t['counts'][:6] and t['counts'][7:9]==[0,0]
            if depth==4:assert r['counts']==t['counts']
        failed=[t for t in cases if not t['full']]
        assert group['complete']==35 and len(failed)==1
        fault,=failed
        assert [fault[k] for k in ('wake','kind','amount','unspent')]==[48,'REJECT94',99,94]
        result['slots'][str(depth)]=dict(complete=35,failed=fault,
            elapsed_sum_ms=sum(t['counts'][6] for t in cases),
            wait_sum_ms=sum(t['counts'][10] for t in cases),
            max_wait_ms=max(t['counts'][11] for t in cases),
            max_calls=max(t['counts'][14] for t in cases),
            longer_peak=sum(t['counts'][11]>r['counts'][11] for t,r in zip(cases,rows)))
        if depth>4:
            recovery=one(AudioPreemption(),depth,48,'REJECT94',5,video=True)
            assert recovery==dict(fault,amount=5,unspent=0)
            result['video_recovery'].append(dict(slots=depth,old_prompt_complete=False,
                old_ack=5,new_session=38,new_blocks=1,new_ack=1,video_ack=4))
    for a,b in zip(groups[1]['cases'],groups[2]['cases'],strict=True):
        assert a['counts']==b['counts'] and a['unspent']==b['unspent']
    return result


if __name__=='__main__':
    slots,=sys.argv[1:]
    report=compare([run(n) for n in (4,9,10)]) if slots=='all' else run(int(slots))
    print(json.dumps(report,indent=2))
