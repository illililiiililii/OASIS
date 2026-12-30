"""Check both ends of a normal-menu A010 restore, including FAT ownership."""
from hashlib import sha256
import json
import sys
from check89_early import audit_applied, OWNED
from check100_layout import DOC, RUN, PRIOR, APPLIED, source, lab, SEED, review, analyze, partition, TARGET
from gates46_resume import stock


def audit(js,trace,receipt):
    assert js[-1][1]==receipt['pin']
    prefix=audit_applied(js,review('enhanced'),trace)
    suffix=analyze(js,trace)
    assert suffix['journal']==js[-1][1] and prefix['until']<suffix['deleted']
    assert set(prefix['events'])==OWNED and len(suffix['steps'])==21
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
        result=audit(js,args[0],record[phase])
    else:
        raise ValueError('first or second with pinned virtual trace hash')
    return dict(physical=False,cycle=mode,**result)


if __name__=='__main__':
    print(json.dumps(run(*sys.argv[1:]),indent=2))
