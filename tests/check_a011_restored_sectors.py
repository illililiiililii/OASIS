"""Account for byte differences after two normal-menu restores. No media writes."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from struct import unpack_from
import sys

from av9_inventory import PyFatBytesIOFS,snapshot
from check_a011_cycle import HOME,SEED,ORDER,lab,read_disk,record
from check_a011_pair import OEM,OFFICIAL,read,hashes

PINS={
    'A011-R1':'34229ec7fcb8101fc7f6057bdd1cfc1e7dde55a2419970ea5b805b8df09706f5',
    'A011-R6':'9e8a6f3839a9ecc9e99bfc56f87531e33d2d4e46a2d76d4dc5fb8530abc2fe39',
}


def load(revision,stock):
    root=HOME/(revision+'-enhanced-cycle1')
    path=root/'restore-applied.json'
    assert path.resolve(strict=True)==path
    report=path.read_bytes()
    assert sha256(report).hexdigest()==PINS[revision]
    data=json.loads(report)
    assert data['version']==revision and data['profile']=='enhanced' and not data['physical']
    item=record('enhanced',revision)
    assert data['pins']==item['pins'] and data['rollback_pins']==item['rollback_pins']
    assert data['seed']['pin']==SEED[1] and ORDER[-2]=='restore-applied'
    js=[SEED]+[(root/phase/'writes.bin',data[phase]['pin']) for phase in ORDER[:-1]]
    assert all(p.resolve(strict=True)==p for p,_ in js)
    with lab.hold(lab.STOCK,lab.MEDIA,js):
        volume=read_disk(js)
    final=data['restore-applied']
    actual=snapshot(volume,'rollback',stock,{})
    assert json.loads(json.dumps(actual))==final['raw']
    assert actual['members']==119 and actual['differing']==0 and final['marker'] is None
    assert len(volume)==524288*512 and volume[13]==1
    directories=set()
    with PyFatBytesIOFS(BytesIO(volume)) as fs:
        for name in ['/']+list(fs.walk.dirs('/')):
            first=2 if name=='/' else fs._get_dir_entry(name).get_cluster()
            directories.update(fs.fs.get_cluster_chain(first))
    return volume,directories,final['media']


def kind(sector,raw,dirs):
    if sector<3072:return 'reserved'
    if sector<12288:return 'fat'
    cluster=sector-12288+2
    if cluster in dirs:return 'directory'
    return 'file' if unpack_from('<I',raw,3072*512+4*cluster)[0]&0xfffffff else 'free'


def directory_differences(left,right):
    # The first zero slot terminates a FAT directory, while E5 is a deleted
    # entry. Do not decode private filenames or report raw directory bytes.
    fields=(
        (11,'name'),(12,'attributes'),(13,'case'),(14,'creation_fraction'),
        (16,'creation_time'),(18,'creation_date'),(20,'access_date'),
        (22,'start_high'),(24,'write_time'),(26,'write_date'),(28,'start_low'),(32,'size'))
    for pos in range(0,512,32):
        old,new=left[pos:pos+32],right[pos:pos+32]
        if old==new:continue
        if old[0]!=new[0] or old[11]!=new[11]:
            yield 'entry_type_or_name'
        elif not old[0] or old[11]==15:
            yield 'empty_or_long_name'
        else:
            prefix='deleted_' if old[0]==0xe5 else 'active_'
            begin=0
            for end,field in fields:
                if old[begin:end]!=new[begin:end]:yield prefix+field
                begin=end


def compare():
    if not __debug__:raise ValueError('strict PC checks required')
    stock={k:bytes.fromhex(v) for k,v in hashes(read(OEM/'GD13MY',OFFICIAL)).items()}
    (a,ad,am),(b,bd,bm)=[load(k,stock) for k in PINS]
    stats=Counter()
    fields=Counter()
    for i in range(0,len(a),512):
        if a[i:i+512]==b[i:i+512]:continue
        key=kind(i//512,a,ad)+'_to_'+kind(i//512,b,bd)
        stats[key]+=1
        if key=='directory_to_directory':
            fields.update(directory_differences(a[i:i+512],b[i:i+512]))
    return dict(physical=False,phase='restore-applied',receipts=PINS,stock_members=len(stock),
                equal_media_runs=am['runs']==bm['runs'],extents=[am['extents'],bm['extents']],
                same_directory_clusters=ad==bd,changed_sectors=sum(stats.values()),classes=stats,entry_fields=fields)


if __name__=='__main__':
    if sys.argv[1:]:raise ValueError('fixed PC inputs only')
    print(json.dumps(compare(),indent=2))
