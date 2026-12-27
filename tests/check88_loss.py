"""Isolate one dropped virtual MMC request, or a prefix cut, after loss of the marker."""
from pathlib import Path
from collections import Counter
import json
from check88_order import applied
from oasis88_package import lab, DOC
from gates46_return import read_disk
from oasis27_analyze import records
from audit_gd13my_oem_app import allocation_stats
from hashlib import sha256
from struct import unpack_from
import sys


def state(data,slot):
    # No mount of a broken volume. Reject mirror disagreement before following a chain.
    assert data[slot]==0xe5
    if data[3072*512:7680*512]!=data[7680*512:12288*512]:
        return 'mirror_mismatch'
    try:
        info=allocation_stats(data,512000)
    except ValueError as err:
        if 'length mismatch' in str(err) or 'cyclic raw' in str(err):
            return 'bad_chain'
        raise
    assert not info['bad']
    if info['unowned']:
        return 'unowned_'+str(info['unowned'])
    return 'allocated'


def examine(kind,action):
    if not __debug__: raise ValueError('assertions required')
    root=DOC/'oasis88'
    paths=applied(kind,action)
    journal,pin=paths[-1]
    trace=journal.parent/'oem.mmc'
    prefix=root/(kind+'-'+action)
    expected=json.loads(Path(str(prefix)+'-window.json').read_bytes())
    assert expected['journal']==pin and expected['trace']==lab.file_hash(trace)
    cut,=[x['command'] for x in expected['changes'] if not x['listed']][:1]
    first=lab.DISK_START_LBA+2048
    with lab.hold(lab.STOCK,lab.MEDIA,paths),lab.read_share(trace):
        v=read_disk(paths[:-1])
        assert len(v)==524288*512 and unpack_from('<I',v,36)[0]==4608 and v[13]==1
        pos=12288*512+expected['entry_offset']
        assert v[pos:pos+11]==b'INSTALL A  '
        prior={}
        results=[]
        with trace.open('rb') as f:
            for n,lba,b in records(f):
                i=(lba-first)*512
                assert 0<=i<i+len(b)<=len(v)
                if n>cut:
                    assert len(b)==512 and i not in prior and v[i:i+512]!=b
                    prior[i]=v[i:i+512]
                v[i:i+len(b)]=b
                if n>=cut:
                    results.append((n,state(v,pos)))
        assert n==expected['commands'] and len(prior)==expected['absent_before_final']
        before=sha256(v).hexdigest()
        assert before==sha256(read_disk(paths)).hexdigest()
        missing=[]
        for offset,b in prior.items():
            saved=v[offset:offset+512]
            v[offset:offset+512]=b
            missing.append((offset//512,state(v,pos)))
            v[offset:offset+512]=saved
        assert sha256(v).hexdigest()==before and results[-1][1]=='allocated'
        assert all(status!='allocated' for _,status in missing)
        outcomes=dict(complete_sha256=before,loss=missing,cut_after_command=results,
                      cut_counts=Counter(o for _,o in results[:-1]),loss_counts=Counter(o for _,o in missing),
                      scope='COW request boundaries only. allocated does not certify directory content.')
        print(kind,action,outcomes['cut_counts'],outcomes['loss_counts'],flush=True)
        payload=(json.dumps(outcomes,indent=2)+'\n').encode()
        dst=Path(str(prefix)+'-loss.json')
        if dst.exists():
            assert dst.read_bytes()==payload
        else:
            with dst.open('xb') as f: f.write(payload)


if __name__=='__main__':
    for kind in ('base','enhanced'):
        examine(kind,sys.argv[1])
