"""Confirm the recorded restore marker and the settings before applying the second rollback."""
from hashlib import sha256
from types import SimpleNamespace
import json
from struct import unpack_from

from audit_gd13my_oem_app import verify_raw_chains,verify_allocation
from check87_cycle import AppPartitionOverlay,mount,read_files,lab
from check89_tail import ROOT,FAT,RES
from check_a011_cold_settle import disk3,validate,BASE,COUNT
from check_a011_user_data import settings,compare,USER,SECTORS


def app_change(old,new,marker):
    """The normal menu allocates one marker. All other chains must stay intact."""
    if type(marker)!=int or not 2<=marker<512002:
        raise ValueError('marker range')
    off=marker//128
    block=4*(marker%128)
    keys={RES+off,RES+FAT+off,ROOT,ROOT+marker-2}
    if len(keys)!=4 or old.keys()!=keys or new.keys()!=keys or any(
            len(s)!=512 for d in (old,new) for s in d.values()):
        raise ValueError('not the four marker sectors')
    if old[ROOT][:224]!=new[ROOT][:224] or old[ROOT][288:]!=new[ROOT][288:] or new[ROOT+marker-2][0]!=1:
        raise ValueError('unexpected root edit or marker')
    for k in (RES+off,RES+FAT+off):
        a,b=old[k],new[k]
        if (a[:block]!=b[:block] or a[block+4:]!=b[block+4:] or a[block:block+4]!=bytes(4)
                or not 0xffffff8<=unpack_from('<I',b,block)[0]<=0xfffffff):
            raise ValueError('non-marker FAT change')
    if old[RES+off]!=old[RES+FAT+off] or new[RES+off]!=new[RES+FAT+off]:
        raise ValueError('mismatched marker copies')


def check(root,js,row,disk,marker):
    """Caller holds the original images and all the signed-off journal inputs."""
    from check_a011_cycle import read_disk
    cold=row['install-cold']
    prep=row['restore-prepared']
    assert len(js) in (5,11) and js[-1][1]==prep['pin'] and js[-2][1]==cold['pin']
    original=read_disk(js[:-1])
    assert sha256(original).hexdigest()==cold['raw']['volume_sha256']
    assert verify_raw_chains(disk,512000)==cold['raw']['owned']+1==prep['budget']['0']['final']//512
    with lab.MEDIA.open('rb') as media,lab.STOCK.open('rb') as app:
        image=AppPartitionOverlay(media,app)
        parts=lab.disk_partition_ranges(image.read(512))
        assert tuple(p['lba'][1]-p['lba'][0]+1 for p in parts)==SECTORS
        start,end=parts[0]['lba']
        assert parts[2]['lba']==[BASE,BASE+COUNT-1]
        change=lab.read_update_journal(js[-1][0],parts)
        edits={k-start:b for k,b in change.items() if start<=k<=end}
        last={k:b for k,b in change.items() if BASE<=k<BASE+COUNT}
        assert len(change)==len(edits)+len(last) and prep['overlay_sectors']==[4,0,len(last)]
        prior={k:original[k*512:k*512+512] for k in edits}
        app_change(prior,edits,marker)
        for k,sector in edits.items():original[k*512:k*512+512]=sector
        assert original==disk
        del original
        previous={}
        for i,(path,pin) in enumerate(js[:-1]):
            overlay=lab.read_update_journal(path,parts)
            previous.update((k,b) for k,b in overlay.items() if BASE<=k<BASE+COUNT)
            if not i:
                with mount(image,parts,previous,2) as fs:
                    seed=read_files(fs)
        card=SimpleNamespace(image=image,first_lba=lab.DISK_START_LBA,initial_sectors=previous,overlay={})
        initial=disk3(card)
        settings(initial)
        baseline=sha256(initial).hexdigest()
        if len(js)==11:
            report=root/'install-cold'/'report.json'
            validate(json.loads(report.read_bytes())['stock_menu'],baseline)
        card.overlay=last
        final=disk3(card)
        owned=settings(final)
        assert owned*512==prep['budget']['2']['final']
        with mount(image,parts,previous|last,2) as fs:
            assert verify_allocation(fs,list(fs.walk.files('/')),USER)==owned
            different=compare(seed,read_files(fs))
        assert different==prep['changed_from_user_snapshot']
    return dict(app_sectors=sorted(edits),marker=marker,extra_clusters=1,
                before_settings=baseline,after_settings=sha256(final).hexdigest(),
                owned=owned,settings_files=18,settings_differences=len(different),map_sectors_changed=0)
