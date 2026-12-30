"""Check both ends of a normal-menu A010 restore, including FAT ownership."""
from hashlib import sha256
import json
import sys
from check89_early import audit_applied, OWNED
from check100_layout import DOC, RUN, PRIOR, APPLIED, source, lab, SEED, review, analyze, partition, TARGET
from gates46_resume import stock


SECOND_TRACE='5d01dfddc50d9d1619510500b3fb999eeda7a6104e5a98aaaf514b3eaaf4ddbf'
SECOND_JOURNAL='f5bdda5361896c394b47cff7af6d52b22d7fb027b9a33a2d68cd341ab78cfca5'


def check_geometry(proof,second):
    """Require the exact mirrored FAT writes for the original manager chain."""
    from check89_tail import RES,FAT
    steps=proof['steps']
    assert proof['same_chain_as_old_exe'] and proof['backup_clusters']==969
    assert proof['marker_cluster']==1509
    first=177205 if second else 323927
    end=first+969
    expected=[]
    for role,lo,hi in [('marker',1509,1510),('manager_backup',first,end)]:
        for page in range(lo//128,(hi-1)//128+1):
            a,b=max(page*128,lo),min((page+1)*128,hi)
            for copy in (0,1):
                expected.append(dict(owner=role,copy=copy,sector=RES+page+copy*FAT,
                                     first=a,last=b-1,count=b-a))
    assert len(steps)==(19 if second else 21)
    assert steps[2]==dict(cmd=proof['deleted']+3,owner='manager_backup_directory',
                          sector=334707,lfn=0,short=32)
    assert [{k:v for k,v in s.items() if k!='cmd'} for s in steps[:2]+steps[3:]]==expected
    assert all(s['cmd']==proof['deleted']+i for i,s in enumerate(steps,1))


def audit(js,trace,receipt,*,second=False):
    assert js[-1][1]==receipt['pin']
    prefix=audit_applied(js,review('enhanced'),trace)
    suffix=analyze(js,trace)
    assert suffix['journal']==js[-1][1] and prefix['until']<suffix['deleted']
    assert set(prefix['events'])==OWNED
    check_geometry(suffix,second)
    released=sum(v['clusters'] for v in prefix['events'].values())
    assert released==5687
    files,dirs,geometry=partition(js,stock(),receipt)
    assert len(files)==119 and len(dirs)==16
    return dict(released_clusters=released,files=len(files),geometry=geometry,
                media_extents=len(files[TARGET]),release=prefix,tail=suffix)


def run(mode,*args):
    if not __debug__ or RUN.resolve()!=RUN or lab.disk_usage(lab.WORK).free<14<<30:
        raise ValueError('checked overlay only')
    ref=DOC.parent/'oasis89'
    raw=(ref/'normal-enhanced.json').read_bytes()
    assert sha256(raw.replace(b'\r\n',b'\n')).hexdigest()==PRIOR
    old=json.loads(raw)
    js,_=source('enhanced')
    assert js[0]==SEED and [h for _,h in js]==old['pins'] and len(js)==7
    if mode=='first' and not args:
        result=audit(js[:-1],old['tail']['trace'],old['restore-applied'])
        assert result['tail']==old['tail']
        assert result['release']==json.loads((ref/'release-enhanced.json').read_bytes())
    elif mode=='second' and len(args)==1:
        phase='restore-applied'
        record=json.loads((DOC/'rear101-restore-applied.json').read_bytes())
        assert record==json.loads((RUN/(phase+'.json')).read_bytes()) and not record['physical']
        assert record['first_return']==js[-1][1]
        for k in ('install-prepared','install-applied','install-cold','restore-prepared',phase):
            f=RUN/k/'writes.bin'
            assert f.resolve(strict=True)==f and lab.file_hash(f)==record[k]['pin']
            js.append((f,record[k]['pin']))
        assert js[8][1]==APPLIED
        assert args[0]==SECOND_TRACE and js[-1][1]==SECOND_JOURNAL
        result=audit(js,args[0],record[phase],second=True)
        from check100_layout import compare
        assert js[5][1]==old[phase]['pin']
        a,d,_=partition(js[:6],stock(),old[phase])
        b,e,_=partition(js,stock(),record[phase])
        assert [list(x) for x in b[TARGET]]==record[phase]['media']['runs']
        result['comparison']=dict(files=compare(a,b),directories=compare(d,e),
                                  media=[a[TARGET],b[TARGET]])
    else:
        raise ValueError('first or second with pinned virtual trace hash')
    return dict(physical=False,cycle=mode,**result)


if __name__=='__main__':
    print(json.dumps(run(*sys.argv[1:]),indent=2))
