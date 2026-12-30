"""Reconcile every occupied cluster at the two real virtual-menu prepare checkpoints."""
import json
from check98_repeat import RUN, DOC, lab, SEED, source, v, mount, read_sectors, read_files, stock
from check89_layout import runs,describe


def owners(chain,expected,charged):
    with (lab.hold(lab.STOCK,lab.MEDIA,chain) as free,
          lab.MEDIA.open('rb') as usb,lab.STOCK.open('rb') as disk):
        image=v.AppPartitionOverlay(usb,disk)
        parts,delta=read_sectors(image,chain)
        with mount(image,parts,delta,0) as fs:
            files=read_files(fs)
            assert fs.readbytes('/install.a')==b'\x01'
            del files['/install.a']
            assert files==expected
            dirs=['/',*fs.walk.dirs('/')]
            occupied=set()
            groups={}
            for path in dirs+list(fs.walk.files('/')):
                item=fs._get_dir_entry(path)
                root=item.get_cluster()
                ids=list(fs.fs.get_cluster_chain(root)) if root else []
                assert len(set(ids))==len(ids) and occupied.isdisjoint(ids)
                occupied.update(ids)
                if path in dirs:
                    groups[path.casefold()]=len(ids)
                else:
                    assert len(ids)==(item.filesize+511)//512
            assert len(occupied)*512==charged and free+len(occupied)==393214
            # The prepare marker is separate from the original application files.
            return groups,len(occupied),len(runs(describe(fs)[0]))


def run():
    if not __debug__:
        raise ValueError('offline audit required')
    phase='install-prepared'
    chain,receipt=source('enhanced')
    control=json.loads((DOC.parent/'oasis89/normal-enhanced.json').read_bytes())
    assert chain[0]==SEED and [p for _,p in chain]==control['pins']
    assert 'synthetic_marker' not in receipt
    second=json.loads((DOC/'rear99-prepared.json').read_bytes())
    assert second==json.loads((RUN/(phase+'.json')).read_bytes())
    assert second['first_return']==chain[-1][1]
    journal=RUN/phase/'writes.bin'
    assert journal.resolve(strict=True)==journal and lab.file_hash(journal)==second[phase]['pin']
    expected=stock()
    assert len(expected)==119
    a,m,x=owners(chain[:2],expected,control[phase]['budget']['0']['final'])
    b,n,y=owners(chain+[(journal,second[phase]['pin'])],expected,second[phase]['budget']['0']['final'])
    changes={p:[a.get(p,0),b.get(p,0)] for p in sorted(a.keys()|b.keys()) if a.get(p)!=b.get(p)}
    assert n-m==sum(j-i for i,j in changes.values())==1
    return dict(physical=False,prepared_only=True,app_files=119,clusters=[m,n],
                media_extents=[x,y],directories=changes)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
