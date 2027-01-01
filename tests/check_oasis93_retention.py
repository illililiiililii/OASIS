"""Replay complete .061 PC transactions and detect even temporary RBMedia damage."""
from hashlib import sha256
from io import BytesIO
import json

from audit_gd13my_oem_app import verify_raw_chains,PyFatBytesIOFS
from check_a011_cycle import lab,SEED,ORDER,read_disk
from check_a011_user_data import audit_volumes
from check_a011_camera import installed
from check89_tail import RES,FAT,ROOT,records
from check_oasis93_side import VERSION,OWN,TARGET
from check_oasis93_stage import RUN,UP,receipt
from oasis29_interlock import START,LIMIT,FLOOR
from oasis_a011_release import require_side93

FIRST=14812
COUNT=152767
SECTOR=ROOT+FIRST-2
END=SECTOR+COUNT


def protected(offset,block,volume):
    """The shared first/last FAT sectors may contain unrelated entries."""
    if len(block)%512 or not block or not 0<=offset<offset+len(block)//512<=524288:
        raise ValueError('unexpected APP transfer')
    stop=offset+len(block)//512
    if offset<END and SECTOR<stop:
        raise ValueError('write to original RBMedia data')
    for start in (RES,RES+FAT):
        a=max(offset*512,start*512+4*FIRST)
        b=min(stop*512,start*512+4*(FIRST+COUNT))
        if a<b and volume[a:b]!=block[a-offset*512:b-offset*512]:
            raise ValueError('changed original RBMedia FAT entry')


def transaction(path,before,got,installed_map):
    file=path/'oem.mmc'
    assert file.resolve(strict=True)==file and got['media']['runs']==[[FIRST,COUNT]]
    prefix=None
    if 'release' in got:
        proof=got['release']
        require_side93(proof['events'])
        prefix=proof['until']
    with lab.hold(lab.STOCK,lab.MEDIA,before),lab.read_share(file):
        assert lab.file_hash(file)==got['tail']['trace']
        volume=read_disk(before)
        assert len(volume)==524288*512
        start=verify_raw_chains(volume,512000)
        pin=installed_map[TARGET]
        assert sha256(volume[SECTOR*512:SECTOR*512+78216449]).hexdigest()==pin
        with file.open('rb') as stream:
            for index,lba,block in records(stream):
                i=lba-START
                protected(i,block,volume)
                volume[i*512:i*512+len(block)]=block
                if index==prefix:
                    after=verify_raw_chains(volume,512000)
                    assert start-after==39222
                    expected={p:d for p,d in installed_map.items() if p not in OWN}
                    expected['/install.a']=sha256(b'\x01').hexdigest()
                    with PyFatBytesIOFS(BytesIO(volume)) as fs:
                        paths=list(fs.walk.files('/'))
                        assert len(paths)==len(expected)==120
                        assert {p.casefold():sha256(fs.readbytes(p)).hexdigest() for p in paths}==expected
        assert index==got['completion']['commands']
        assert sha256(volume).hexdigest()==got['raw']['volume_sha256']
        assert verify_raw_chains(volume,512000)==got['raw']['owned']
    peak=got['budget']['0']['peak']
    if peak%512 or peak//512>LIMIT-2-FLOOR:
        raise ValueError('budget overrun')
    row=dict(trace=got['tail']['trace'],peak_bytes=peak,margin_clusters=LIMIT-2-FLOOR-peak//512,
             commands=index,rb_data_writes=0,rb_fat_changes=0,post_marker=got['completion']['post_marker'])
    if prefix:
        row.update(early_release=prefix,freed=start-after,original_files_at_release=119)
    return row


def audit(side):
    if not __debug__ or side not in ('install','restore'):
        raise ValueError('fixed R15 cycle only')
    journals,actual=installed('a011r15-enhanced'+('-undo' if side=='restore' else ''))
    phases=ORDER if side=='restore' else ORDER[:3]
    assert len(journals)==1+len(phases) and journals[0]==SEED
    name=RUN/(side+'-cold.json')
    assert name.resolve(strict=True)==name
    digest=lab.file_hash(name)
    history=json.loads(name.read_bytes())
    assert lab.file_hash(UP/'installed.json')==receipt()['pins'][1]
    installed_map=json.loads((UP/'installed.json').read_bytes())
    assert installed_map[TARGET]==actual[TARGET].hex()
    steps=[('seed',None)]
    rows={}
    for k,phase in enumerate(phases,1):
        value=history[phase]
        assert journals[k]==(RUN/phase/'writes.bin',value['pin'])
        steps.append((phase,value))
        if phase.endswith('applied'):
            rows[phase]=transaction(RUN/phase,journals[:k],value,installed_map)
        if phase.endswith('cold'):
            assert value['media']['runs']==[[FIRST,COUNT]]
            rows[phase]=dict(files=value['app_count'],after_menu=value['completion']['later_writes'],
                             image=lab.file_hash(RUN/phase/'oem.png'))
    user=audit_volumes(RUN,journals,steps,VERSION,side,digest,'cycle1',None,None)
    assert lab.file_hash(name)==digest
    return dict(version=VERSION,physical=False,release=False,data=user,transactions=rows)


if __name__=='__main__':
    import sys
    print(json.dumps(audit(*sys.argv[1:]),indent=2))
