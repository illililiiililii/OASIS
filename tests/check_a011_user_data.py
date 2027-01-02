"""Offline .061 DiskA2 identity and DiskA3 allocation after each recorded menu transition."""
from hashlib import sha256
from struct import unpack_from
import json
import sys

from audit_gd13my_oem_app import verify_chain_accounting,verify_allocation
from check87_cycle import PREF, AppPartitionOverlay, mount, read_files
from check_a011_early_space import COLD as PREVIOUS, R12, R13
from check_a011_pair import R14
COLD=PREVIOUS|{R14:'e0a47fed27aae7337f13d6ccb79213ccc3028ef95784e35e3aec101778c35af5'}
from check_a011_lineage import audit_start,verify_origin,check_install_pin
from check_a011_restore_receipt import HOME, ORDER, lab, read_receipt

SECTORS=(524288,7340032,131072)
LOG='/drfish/ergpsres.log'
USER=129006
MAP_SHA='fbb98060ee11ca485e1b3277454acda19627f50758f56f31ff012c35b4d77750'


def settings(volume):
    if (len(volume)!=SECTORS[2]*512 or unpack_from('<HBHB',volume,11)!=(512,1,32,2)
            or unpack_from('<IIII',volume,32)!=(131072,1017,0,2)
            or volume[:512]!=volume[3072:3584] or volume[510:512]!=b'\x55\xaa'
            or unpack_from('<II',volume,32*512)!=(0xffffff8,0xfffffff)):
        raise ValueError('unexpected settings metadata')
    return verify_chain_accounting(volume,USER)


def compare(before,now):
    if len(now)!=18 or now.keys()!=before.keys() or LOG not in now:
        raise ValueError('settings membership changed')
    if now['/navi/bkuphcs'].hex()!=PREF:
        raise ValueError('profile changed')
    diff=sorted(k for k in before if before[k]!=now[k])
    if set(diff)-{LOG}:raise ValueError('non-log data changed')
    return diff


def stream_hash(image,count):
    digest=sha256()
    while count:
        block=image.read(min(count,1<<20))
        if not block:raise ValueError('short map volume')
        digest.update(block)
        count-=len(block)
    return digest.hexdigest()


def run(version,side,cycle='cycle1',repeat=None):
    if not __debug__ or version not in COLD or side not in ('install','restore'):
        raise ValueError('pinned PC receipts only')
    root,journals,proof,_=audit_start('enhanced',version,cycle)
    assert root.resolve(strict=True)==root
    phases=ORDER[:3] if side=='install' else ORDER
    previous=None
    sequence=[('seed',None)]
    if proof:
        first,digest=read_receipt(HOME/f'{version}-enhanced-cycle1','restore-cold','enhanced',version)
        assert digest==proof['receipt']
        sequence.extend(('cycle1/'+phase,first[phase]) for phase in ORDER)
    for phase in phases:
        receipt,pin=read_receipt(root,phase,'enhanced',version)
        verify_origin(receipt,proof)
        if phase=='install-cold':check_install_pin(cycle,pin,COLD[version],repeat)
        sequence.append((phase,receipt[phase]))
        if previous is not None:
            assert {k:v for k,v in receipt.items() if k!=phase}==previous
        previous=receipt
        journals.append((root/phase/'writes.bin',receipt[phase]['pin']))
    return audit_volumes(root,journals,sequence,version,side,pin,cycle,proof,repeat)


def audit_volumes(root,journals,sequence,version,side,pin,cycle,proof,repeat):
    if not __debug__ or root.resolve(strict=True)!=root:
        raise ValueError('checked local menu root only')
    assert all(path.resolve(strict=True)==path for path,_ in journals)
    history={}
    with lab.hold(lab.STOCK,lab.MEDIA,journals),lab.MEDIA.open('rb') as media,lab.STOCK.open('rb') as app:
        image=AppPartitionOverlay(media,app)
        parts=lab.disk_partition_ranges(image.read(512))
        assert [p['index'] for p in parts]==[0,1,2]
        assert tuple(p['lba'][1]-p['lba'][0]+1 for p in parts)==SECTORS
        (_,app_end),(start,end),(base,limit)=[p['lba'] for p in parts]
        assert app_end+1==start and end+1==base and image.end==(start-lab.DISK_START_LBA)*512
        image.seek(image.end)
        map_hash=stream_hash(image,SECTORS[1]*512)
        if map_hash!=MAP_SHA:raise ValueError('map volume changed since R13 install audit')
        with mount(image,parts,{},1) as fs:
            paths=list(fs.walk.files('/'))
            assert len(paths)==914 and len(set(p.casefold() for p in paths))==914
            map_bytes=sum(fs._get_dir_entry(p).filesize for p in paths)
            assert map_bytes==3346862982
        image.seek((base-lab.DISK_START_LBA)*512)
        data=bytearray(image.read(SECTORS[2]*512))
        overlays={}
        for (phase,row),(path,_) in zip(sequence,journals,strict=True):
            changes=lab.read_update_journal(path,parts)
            user={lba:v for lba,v in changes.items() if base<=lba<=limit}
            assert not any(start<=lba<=end for lba in changes)
            for lba,sector in user.items():
                offset=(lba-base)*512
                data[offset:offset+512]=sector
            overlays.update(user)
            owned=settings(data)
            if (cycle=='cycle2' or version in (R14,'A011-R15','A011-R16','A011-R17')) and phase in ('install-cold','restore-cold'):
                from check_a011_cold_settle import validate
                report=root/phase/'report.json'
                assert report.resolve(strict=True)==report
                validate(json.loads(report.read_bytes())['stock_menu'],sha256(data).hexdigest())
            with mount(image,parts,overlays,2) as fs:
                assert verify_allocation(fs,list(fs.walk.files('/')),USER)==owned
                now=read_files(fs)
            if phase=='seed':
                assert len(user)==len(changes)==3067
                before=now
            diff=compare(before,now)
            if phase!='seed':
                assert row['settings_count']==18
                assert row['overlay_sectors']==[len(changes)-len(user),0,len(user)]
                assert row['changed_from_user_snapshot']==diff
                if phase.endswith('applied'):assert not user
            history[phase]=dict(user_overlay=len(user),owned=owned,files=len(now),
                                different=len(diff),both_fats_equal=True,map_overlay=0)
    return dict(version=version,side=side,physical=False,release=False,receipt=pin,
                **({'cycle':2,'first_return':proof,'cold_install':repeat} if proof else {}),
                map_partition_sha256=map_hash,map_files=len(paths),map_bytes=map_bytes,
                map_sectors=SECTORS[1],profile_retained=True,history=history)


if __name__=='__main__':
    if len(sys.argv) not in (3,5):raise ValueError('revision and side required')
    print(json.dumps(run(*sys.argv[1:]),indent=2))
