"""Check UComH_New against existing A009 journals. No boot or partition writes."""
from hashlib import sha256
import json
from gates46_resume import AppPartitionOverlay,mount,lab
from gates47_results import MANAGER,BASE
from oasis32_view import installed


def audit():
    if not __debug__:raise RuntimeError()
    journals=installed(a009=True,service=True)
    reference=json.loads(BASE.read_bytes())
    results={}
    with lab.hold(lab.STOCK,lab.MEDIA,journals),lab.MEDIA.open('rb') as m,lab.STOCK.open('rb') as disk:
        image=AppPartitionOverlay(m,disk)
        parts=lab.disk_partition_ranges(image.read(512))
        sec={}
        for i,stage in enumerate(('stock','prepared','applied','cold')):
            changes={}
            if i:
                p,h=journals[i-1]
                assert lab.file_hash(p)==h
                changes=lab.read_update_journal(p,parts)
                sec.update(changes)
            with mount(image,parts,sec,0) as fs:
                name,=(n for n in fs.walk.files('/') if n.lower()==MANAGER)
                data=fs.readbytes(name)
                observed=dict(bytes=len(data),sha256=sha256(data).hexdigest())
                assert observed==reference['stock_app' if i<2 else 'a009_app'][MANAGER]
                fat=fs.fs
                entry=fat.root_dir.get_entry(name)
                slots=fat.get_cluster_chain(entry.get_cluster())
                lbas=[parts[0]['lba'][0]+fat.get_data_cluster_address(c)//512+j
                      for c in slots for j in range(fat.bytes_per_cluster//512)]
                assert len(lbas)==len(set(lbas))==(len(data)+511)//512
                count=len(set(lbas).intersection(changes))
                assert count==(len(lbas) if i==2 else 0)
                results[stage]=dict(**observed,first_lba=lbas[0],file_sectors=len(lbas),written=count)
    return results


if __name__=='__main__':
    print(json.dumps(audit(),indent=2))
