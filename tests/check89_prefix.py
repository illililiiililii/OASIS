"""Offline interruption replay before any OASIS-specific delete or APP unpack."""
from struct import unpack_from
import json,sys
from check89_tail import DOC,lab,records,cluster,RES,FAT,ROOT,applied
from check89_cycle import source
from gates46_return import read_disk
from oasis29_interlock import START
from audit_gd13my_oem_app import allocation_stats


def inspect(volume,idx,m):
    pos=ROOT*512+idx
    short=volume[pos:pos+32]
    assert short[:11]==b'INSTALL A  ' and cluster(short)==m
    n=unpack_from('<I',short,28)[0]
    values=[unpack_from('<I',volume,(RES+i*FAT)*512+4*m)[0]&0xfffffff for i in (0,1)]
    assert all(v in (0,0xfffffff) for v in values)
    try:
        count=allocation_stats(volume,512000)
        assert not count['unowned'] and not count['bad']
        state='intact'
    except ValueError as e:
        state=str(e)
        if values[0]!=values[1]:assert state=='FAT disagreement'
        elif values==[0,0]:
            # Nonzero head, zero FAT link. The ownership walk encounters
            # cluster 0 on its second iteration, not the original head.
            assert state=='Invalid, shared or cyclic raw DiskA cluster 0'
        else:
            assert n==0 and state==f'DiskA length mismatch at {m}: need 0, found 1'
    return dict(size=n,fat=values,valid_byte=bool(n==1 and volume[(ROOT+m-2)*512]==1),
                ownership=state)


def sample(kind,side):
    if side=='install':
        job=json.loads((DOC/'oasis88'/(kind+'-install-window.json')).read_bytes())
        js=applied(kind,'install')
    else:
        js=source(kind)[0][:-1]
        job=json.loads((DOC/'oasis89'/('normal-'+kind+'.json')).read_bytes())['tail']
    assert js[-1][1]==job['journal']
    trace=js[-1][0].parent/'oem.mmc'
    with lab.hold(lab.STOCK,lab.MEDIA,js),lab.read_share(trace):
        assert lab.file_hash(trace)==job['trace']
        vol=read_disk(js[:-1])
        pos=ROOT*512
        idx,=[i for i in range(0,512,32) if vol[pos+i:pos+i+11]==b'INSTALL A  ']
        mark=cluster(vol[pos+idx:pos+idx+32])
        steps=[inspect(vol,idx,mark)]
        k=RES+mark//128
        sequence=(ROOT,k,k+FAT,ROOT+mark-2,ROOT,k,k+FAT)
        with trace.open('rb') as stream:
            for n,lba,data in records(stream):
                assert len(data)==512 and lba==START+sequence[n-1],(n,lba-START,mark)
                j=(lba-START)*512
                vol[j:j+512]=data
                steps.append(inspect(vol,idx,mark))
                if n==7:break
        assert len(steps)==8
        assert [j for j,v in enumerate(steps) if v['ownership']=='intact']==[0,7]
        return dict(trace=job['trace'],journal=job['journal'],marker=mark,relative_lba=sequence,after=steps)


if __name__=='__main__':
    assert __debug__
    for kind in ('base','enhanced'):
        for side in ('install','restore'):
            report=sample(kind,side)
            key=kind+'-'+side
            p=DOC/'oasis89'/(key+'-prefix.json')
            raw=(json.dumps(report,indent=2)+'\n').encode()
            if p.exists():assert p.read_bytes()==raw
            else:
                with p.open('xb') as f:f.write(raw)
            print(key,report['marker'],[s['ownership'] for s in report['after']])
