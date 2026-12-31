"""Predict R13 post-marker ownership from the manager *before* applying the update."""
from check_a011_manager_window import ROOT,RES,FAT,slot,sector,contiguous,extents,links_and_bytes
from hashlib import sha256

MANAGERS={
    'install':(495104,'be9fbee622233b65a6f6c5775cee98fa93017ccf115ab53beb181a2ca6b3c029'),
    'restore':(496128,'1a12e52d085ffe0b050eeccdac6b8b66e96ae5e126c08da776eefa0397928c45')
}


def groups(head,n):
    """Split the previous manager's exact allocation at FAT sector boundaries."""
    if type(head)!=int or head<2 or n not in (967,969) or head+n>512002:
        raise ValueError('unknown manager chain')
    for start,count in extents((head,n*512)):
        end=start+count
        while start<end:
            boundary=min(end,128*(start//128+1))
            yield start,boundary-1
            start=boundary


def before(disk,side):
    size,digest=MANAGERS[side]
    head,length=slot(disk,ROOT+2,7,'ucomh_new.exe')
    marker=slot(disk,ROOT,8,'install.a')
    if (length!=size or not marker or marker[1]!=1 or not 2<=marker[0]<512002 or
            any(k<=marker[0]<k+n for k,n in extents((head,length))) or
            sector(disk,ROOT+marker[0]-2)[0]!=1 or
            not all(contiguous(disk,f,marker[0],1) for f in (RES,RES+FAT))):
        raise ValueError('unexpected previous manager or marker')
    payload=links_and_bytes(disk,(head,length))
    if payload is None or sha256(payload).hexdigest()!=digest:
        raise ValueError('previous manager mismatch')
    return head,marker[0]


def plan(side,head,marker):
    rows=[]
    def pair(owner,a,b):
        for copy in (0,1):
            rows.append(dict(sector=RES+copy*FAT+a//128,owner=owner,copy=copy,
                             first=a,last=b,count=b-a+1))
    pair('marker',marker,marker)
    rows.append(dict(sector=ROOT+322421-2,owner='manager_backup_directory',lfn=0,short=32))
    # A single FAT sector may include two disjoint parts of the old file.
    # Verify the exact cleared entries again against the prior chain in check89_tail.
    sectors={}
    for a,b in groups(head,MANAGERS[side][0]//512):
        sectors.setdefault(a//128,[]).extend(range(a,b+1))
    for owned in sectors.values():
        pair('manager_backup',owned[0],owned[-1])
        for r in rows[-2:]:
            r['count']=len(owned)
    return rows


def verify(side,head,marker,tail):
    size,digest=MANAGERS[side]
    target=MANAGERS['install' if side=='restore' else 'restore'][1]
    rows=plan(side,head,marker)
    expected=[dict(row,cmd=tail['deleted']+i) for i,row in enumerate(rows,1)]
    if (not tail['same_chain_as_old_exe'] or tail['marker_cluster']!=marker or
            tail['backup_sha256']!=digest or tail['manager_sha256']!=target or
            tail['backup_clusters']!=size//512 or tail['steps']!=expected):
        raise ValueError('previous manager does not predict the complete post-marker trace')
    return len(rows)


PINS={
    'install':'b512d9272f6967889788b1925f30362dd490c5809640a01fc4d689e528a1330d',
    'restore':'caec858ba6a5672c3b0062c4d3744c00e29929da171f0072f5b2d97ec27af44f',
}


def preparation(side):
    from pathlib import Path
    import json
    if not __debug__ or side not in PINS:raise ValueError('unrecognized action')
    path=(Path(__file__).resolve().parents[1]/'docs/research/gd13my-hardware-acceleration'
          /'oasis91'/('a011-r13-cycle2-'+side+'-plan.json'))
    raw=path.read_bytes().replace(b'\r\n',b'\n')
    if path.resolve(strict=True)!=path or sha256(raw).hexdigest()!=PINS[side]:
        raise ValueError('unexpected pre-apply evidence')
    row=json.loads(raw)
    if (row['side']!=side or row['version']!='A011-R13' or row['cycle']!=2 or
            row['physical'] or row['completion_verified'] or
            row['expected']!=plan(side,row['head'],row['marker']) or
            len(row['expected'])!=row['expected_writes']):
        raise ValueError('invalid pre-apply plan')
    return row


def require_preparation(dest,current):
    from check_a011_lineage import read_receipt,R13,ORDER
    record=preparation('restore')
    prepared,pin=read_receipt(dest,'restore-prepared','enhanced',R13)
    if (pin!=record['receipt'] or prepared['restore-prepared']!=record['prepared'] or
            prepared!={k:v for k,v in current.items() if k not in ORDER[4:]}):
        raise ValueError('different second restore preparation')


def match_preparation(report,disk,side,tail):
    r=preparation(side)
    if (r['prior']!=report['first_return']['receipt'] or r['prepared']!=report[side+'-prepared'] or
            r['volume']!=sha256(disk).hexdigest() or r['expected_writes']!=len(tail['steps']) or
            r['expected']!=[{k:v for k,v in step.items() if k!='cmd'} for step in tail['steps']]):
        raise ValueError('different preparation, placement or post-marker trace')


def predict(side):
    """Use only the saved preparation stage, never infer a budget from observed tail length."""
    from check_a011_lineage import audit_start,read_receipt,verify_origin,lab,R13,ORDER
    from check_a011_cycle import read_disk
    from check_a011_restore_receipt import space
    import json
    if side not in MANAGERS or not __debug__:
        raise ValueError('second virtual R13 cycle only')
    root,js,proof,initial=audit_start('enhanced',R13,'cycle2')
    phase=side+'-prepared'
    row,pin=read_receipt(root,phase,'enhanced',R13)
    verify_origin(row,proof)
    prep=row[phase]
    assert prep['marker']=='01' and prep['settings_count']==18 and prep['overlay_sectors'][1]==0
    assert prep['app_count']==(119 if side=='install' else 125)
    assert set(prep['changed_from_user_snapshot'])<={'/drfish/ergpsres.log'}
    if side=='restore':
        from check_a011_lineage import require_cold
        require_cold(root,row)
        for k in ('install-prepared','install-applied','install-cold'):
            previous,_=read_receipt(root,k,'enhanced',R13)
            assert previous=={key:value for key,value in row.items() if key not in ORDER[ORDER.index(k)+1:]}
        initial=row['install-cold']['raw']
        assert row['install-cold']['cold_menu'] and initial==row['install-applied']['raw']
    cap=root/phase/'capacity.json'
    assert cap.resolve(strict=True)==cap
    result=space(json.loads(cap.read_bytes())['0'],prep['budget']['0'],initial['owned']*512)
    assert result['initial']+512==result['final']
    js.extend((root/k/'writes.bin',row[k]['pin']) for k in ORDER[:ORDER.index(phase)+1])
    assert all(p.resolve(strict=True)==p for p,_ in js)
    with lab.hold(lab.STOCK,lab.MEDIA,js):
        disk=read_disk(js)
        head,marker=before(disk,side)
        volume=sha256(disk).hexdigest()
        safety={}
        if side=='restore':
            from check_a011_restore_prepared import check
            safety['before_apply']=check(root,js,row,disk,marker)
    rows=plan(side,head,marker)
    return dict(version=R13,cycle=2,side=side,physical=False,completion_verified=False,
                prior=proof['receipt'],receipt=pin,prepared=prep,space=result,volume=volume,
                head=head,marker=marker,expected_writes=len(rows),expected=rows,**safety)


if __name__=='__main__':
    import json,sys
    print(json.dumps(predict(*sys.argv[1:]),indent=2))
