"""Predict R15 next-install tail size from the restored volume, without applying anything."""
import json
from hashlib import sha256

from check_a011_cycle import lab,SEED,ORDER,read_disk
from check_a011_manager_window import links_and_bytes,ROOT,slot
from check_a011_tail_plan import before,verify,groups,MANAGERS
from check_oasis93_completion import COLD,RUN


def sectors(head,size):
    if (type(head)!=int or type(size)!=int or size not in (495104,496128)
            or not 2<=head or head+size//512>512002):
        raise ValueError('unexpected manager')
    parts=list(groups(head,size//512))
    # Limit this prediction to the verified, contiguous R15 manager entries.
    if (not parts or parts[0][0]!=head or parts[-1][1]!=head+size//512-1
            or any(y+1!=z for (_,y),(z,_) in zip(parts,parts[1:]))
            or any(a//128!=b//128 for a,b in parts)):
        raise ValueError('unreviewed extent geometry')
    count=len({a//128 for a,b in parts})
    return dict(head=head,clusters=size//512,fat_sectors_per_copy=count,
                predicted_commands=3+count*2)


def audit():
    path=RUN/'restore-cold.json'
    if not __debug__ or path.resolve(strict=True)!=path or lab.file_hash(path)!=COLD:
        raise ValueError('fixed R15 first cycle only')
    history=json.loads(path.read_bytes())
    js=[SEED]+[(RUN/k/'writes.bin',history[k]['pin']) for k in ORDER]
    assert all(p.resolve(strict=True)==p for p,_ in js)
    with lab.hold(lab.STOCK,lab.MEDIA,js):
        first={}
        for side in ('install','restore'):
            disk=read_disk(js[:ORDER.index(side+'-prepared')+2])
            head,marker=before(disk,side)
            data=history[side+'-applied']
            seen=verify(side,head,marker,data['tail'])
            row=sectors(head,MANAGERS[side][0])
            assert seen==row['predicted_commands']==data['completion']['post_marker']
            first[side]=row|dict(observed=seen)
        cold=history['restore-cold']
        disk=read_disk(js)
        assert cold['cold_menu'] and cold['raw']==history['restore-applied']['raw']
        assert sha256(disk).hexdigest()==cold['raw']['volume_sha256']
        assert cold['app_count']==119 and cold['marker'] is None
        assert slot(disk,ROOT,8,'install.a') is None
        entry=slot(disk,ROOT+2,7,'ucomh_new.exe')
        blob=links_and_bytes(disk,entry)
        assert (len(blob),sha256(blob).hexdigest())==MANAGERS['install']
        estimate=sectors(*entry)
    assert lab.file_hash(path)==COLD and estimate['predicted_commands']==19
    return dict(source=COLD,physical=False,release=False,first_cycle=first,
                next_install_if_same_manager_and_cleanup_order=estimate,
                second_cycle_executed=False,marker_cluster_known=False,
                power_off_permission=False,completion_verified_for_next_cycle=False)


if __name__=='__main__':
    print(json.dumps(audit(),indent=2))
