"""Offline R13 second-cycle manager and post-marker inspection, before cold confirmation."""
from hashlib import sha256
import json
import sys

from check_a011_completion import cuts,terminal
from check_a011_cycle import read_disk,verify_release
from check_a011_lineage import audit_start,read_receipt,verify_origin,lab,R13,ORDER
from check_a011_manager_window import ROOT,slot,image,replay,extents
from check_a011_restore_receipt import space
from check_a011_tail_plan import before,match_preparation
from check89_tail import analyze


def applied(side):
    if not __debug__ or side not in ('install','restore'):
        raise ValueError('one verified PC phase required')
    root,js,proof,_=audit_start('enhanced',R13,'cycle2')
    phase=side+'-applied'
    src=root/phase
    receipt,pin=read_receipt(root,phase,'enhanced',R13)
    verify_origin(receipt,proof)
    prepared,_=read_receipt(root,side+'-prepared','enhanced',R13)
    assert prepared=={k:v for k,v in receipt.items() if k!=phase}
    previous=prepared[side+'-prepared']
    row=receipt[phase]
    expected=125 if side=='install' else 119
    assert previous['marker']=='01' and row['marker'] is None
    assert row['app_count']==row['raw']['members']==expected and row['settings_count']==18
    assert row['overlay_sectors'][1:]==[0,0] and set(row['changed_from_user_snapshot'])<={'/drfish/ergpsres.log'}
    js.extend((root/k/'writes.bin',receipt[k]['pin']) for k in ORDER[:ORDER.index(phase)+1])
    assert all(p.resolve(strict=True)==p for p,_ in js)
    report,serial,capacity,trace=(src/k for k in ('report.json','oem.serial.log','capacity.json','oem.mmc'))
    assert all(p.resolve(strict=True)==p for p in (report,serial,capacity,trace))
    elapsed=terminal(json.loads(report.read_bytes()),serial.read_bytes(),row['marker_delete'])
    budget=space(json.loads(capacity.read_bytes())['0'],row['budget']['0'],previous['budget']['0']['final'])
    assert budget['final']==row['raw']['owned']*512
    tail=analyze(js,row['tail']['trace'])
    assert tail==row['tail'] and tail['journal']==row['pin']
    if side=='restore':
        assert row['raw']['differing']==0
        verify_release(src/'release.json',row['release'],tail['trace'],R13)
    volume=row['raw']['volume_sha256']
    with lab.hold(lab.STOCK,lab.MEDIA,js),lab.read_share(trace):
        assert lab.file_hash(trace)==tail['trace']
        final=read_disk(js)
        assert sha256(final).hexdigest()==volume
        replacement=slot(final,ROOT+2,7,'ucomh_new.exe')
        assert image(final,replacement,tail)=='new'
        disk=read_disk(js[:-1])
        match_preparation(receipt,disk,side,tail)
        original=slot(disk,ROOT+2,7,'ucomh_new.exe')
        head,marker=before(disk,side)
        assert original[0]==head and marker==tail['marker_cluster']
        result=replay(side,disk,trace,tail,volume,[original,replacement])
        assert disk==final
        del disk
        disk=read_disk(js[:-1])
        with trace.open('rb') as f:
            obs=cuts(disk,f,tail,repeat_side=side)
        assert disk==final
    comparison={}
    if side=='restore':
        from check_a011_cursor import compare
        comparison['placement_check']=compare(marker,extents(replacement),row['media']['runs'])
    return dict(version=R13,cycle=2,physical=False,release=False,cold_verified=False,**comparison,
                prior=proof['receipt'],receipt=pin,app_count=expected,space=budget,
                media=row['media'],original=original,replacement=replacement,marker=marker,
                manager=result,post_marker=len(obs)-1,
                old_extents=extents(original),new_extents=extents(replacement),
                equal_but_incomplete=sum(r['fats_equal'] for r in obs[:-1]),
                marker_to_return_ticks=elapsed,observations=obs)


if __name__=='__main__':
    print(json.dumps(applied(*sys.argv[1:]),indent=2))
