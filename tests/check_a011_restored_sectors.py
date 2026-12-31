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


R12_PIN='78b53724503f373681df1df8efcb07b21d46e269f5764fd642efa69cd92cbb5f'


R13_PIN='19c636bc114259bf0df3d9445469ecc9c76932ca0231c63cb3244fa23477c5d6'


R12_BASE_PIN='74c699b7ec5ee9b43141a0bf4c21084b169218c4ea19d85debd80309a48016dd'


def load(revision,stock,*,profile='enhanced'):
    if profile=='base' and revision=='A011-R12':
        expected=R12_BASE_PIN
    elif profile=='enhanced':
        expected=(PINS|{'A011-R12':R12_PIN,'A011-R13':R13_PIN})[revision]
    else:
        raise ValueError('unreviewed profile')
    root=HOME/(revision+'-'+profile+'-cycle1')
    path=root/'restore-applied.json'
    assert path.resolve(strict=True)==path
    report=path.read_bytes()
    assert sha256(report).hexdigest()==expected
    data=json.loads(report)
    assert data['version']==revision and data['profile']==profile and not data['physical']
    item=record(profile,revision)
    assert data['pins']==item['pins'] and data['rollback_pins']==item['rollback_pins']
    assert data['seed']['pin']==SEED[1] and ORDER[-2]=='restore-applied'
    js=[SEED]+[(root/phase/'writes.bin',data[phase]['pin']) for phase in ORDER[:-1]]
    return restored(js,data,stock)


def restored(js,data,stock):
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
        from check89_layout import describe,runs
        chain=describe(fs)[0]
        assert [list(pair) for pair in runs(chain)]==final['media']['runs']
        files={}
        for path in fs.walk.files('/'):
            item=fs._get_dir_entry(path)
            head=item.get_cluster()
            blocks=tuple(fs.fs.get_cluster_chain(head)) if head else ()
            assert len(blocks)==(item.filesize+511)//512
            files[path.casefold()]=blocks
        assert files.keys()==stock.keys()
    return volume,directories,final['media'],files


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


def movements(left,right):
    from check89_layout import runs
    if left.keys()!=right.keys():raise ValueError('stock set changed')
    moved=[]
    for path,old in sorted(left.items()):
        new=right[path]
        if old==new:continue
        delta=Counter(b-a for a,b in zip(old,new,strict=True))
        moved.append(dict(path=path,first=[old[0],new[0]],last=[old[-1],new[-1]],
                          extents=[len(runs(old)),len(runs(new))],clusters=len(old),
                          changes=[list(row) for row in sorted(delta.items())]))
    return moved


def artwork(volume,media):
    # Locate the stock rear record on the actual restored cluster chain.
    # This is a placement check, never a substitute for an observed DMA.
    from check89_layout import runs,DATA
    clusters=[k for first,n in media['runs'] for k in range(first,first+n)]
    assert len(clusters)==len(set(clusters))==152767
    selected=clusters[151266:152767]
    raw=b''.join(volume[(DATA+c-2)*512:(DATA+c-1)*512] for c in selected)
    offset=77448368-151266*512
    record=raw[offset:offset+768081]
    assert len(record)==768081
    pin=sha256(record).hexdigest()
    assert pin=='0b4b670f904569506ccb5268d1af70bd1c86962ec1859835191709acfbdc614b'
    return dict(clusters=runs(selected),sha256=pin)


def second(stock,expected):
    from check_a011_lineage import audit_start,read_receipt,verify_origin,require_cold,R13
    from check_a011_tail_plan import require_preparation
    root,js,proof,_=audit_start('enhanced',R13,'cycle2')
    row,pin=read_receipt(root,'restore-applied','enhanced',R13)
    if pin!=expected or pin==R13_PIN:raise ValueError('unexpected second return')
    verify_origin(row,proof)
    require_cold(root,row)
    require_preparation(root,row)
    js.extend((root/k/'writes.bin',row[k]['pin']) for k in ORDER[:-1])
    assert len(js)==12
    return restored(js,row,stock)


def unchanged_outside(left,right,replaced):
    if left.keys()!=right.keys() or not replaced<=left.keys():
        raise ValueError('invalid APP inventories')
    stable=left.keys()-replaced
    if any(left[k]!=right[k] for k in stable):
        raise ValueError('unexpected relocation outside rollback')
    return len(stable)


def compare(*,r12=False,profiles=False,r13=False,repeat=None):
    if sum((profiles,r12,r13,repeat is not None))>1:raise ValueError('one comparison required')
    if not __debug__:raise ValueError('strict PC checks required')
    stock={k:bytes.fromhex(v) for k,v in hashes(read(OEM/'GD13MY',OFFICIAL)).items()}
    pins={'A011-R6':PINS['A011-R6'],'A011-R12':R12_PIN} if r12 else PINS
    if r13:pins={'A011-R12':R12_PIN,'A011-R13':R13_PIN}
    if repeat is not None:
        from check_a011_pair import selection
        pins={'cycle1':R13_PIN,'cycle2':repeat}
        a,ad,am,af=load('A011-R13',stock)
        b,bd,bm,bf=second(stock,repeat)
        changed=selection(True)[-1]
        stable=unchanged_outside(af,bf,changed)
        assert len(changed)==12 and stable==107
    elif profiles:
        pins={'base':R12_BASE_PIN,'enhanced':R12_PIN}
        (a,ad,am,af),(b,bd,bm,bf)=[load('A011-R12',stock,profile=k) for k in pins]
    else:
        (a,ad,am,af),(b,bd,bm,bf)=[load(k,stock) for k in pins]
    stats=Counter()
    fields=Counter()
    for i in range(0,len(a),512):
        if a[i:i+512]==b[i:i+512]:continue
        key=kind(i//512,a,ad)+'_to_'+kind(i//512,b,bd)
        stats[key]+=1
        if key=='directory_to_directory':
            fields.update(directory_differences(a[i:i+512],b[i:i+512]))
    extra={}
    if r12 or profiles or r13 or repeat is not None:
        moved=movements(af,bf)
        if r12:
            assert sum(x['first'][0]!=x['first'][1] for x in moved)==fields['active_start_low']
        extra=dict(artwork674=[artwork(a,am),artwork(b,bm)],moved=moved)
        if r13:
            extra.update(unchanged_file_chains=len(stock)-len(moved),
                         same_file_bytes=not moved and not stats['file_to_file'],same_fats=a[3072*512:12288*512]==b[3072*512:12288*512])
        if repeat is not None:
            extra.update(unchanged_outside_rollback=stable,release=False,cold_verified=False,
                         same_fats=a[3072*512:12288*512]==b[3072*512:12288*512])
        if profiles or repeat is not None:
            # Equal contents can mask a change in allocation, e.g. zero-filled
            # sectors. Count cluster ownership independently of byte changes.
            old={c for chain in af.values() for c in chain}
            new={c for chain in bf.values() for c in chain}
            assert len(old)==len(new)==sum(map(len,af.values()))==sum(map(len,bf.values()))
            assert not old.intersection(ad) and not new.intersection(bd)
            assert ad==bd and len(new-old)==len(old-new)
            assert len(new-old)>=stats['free_to_file'] and len(old-new)>=stats['file_to_free']
            extra.update(file_clusters=len(old),relocated_allocation_each_way=len(new-old),
                         identical_bytes_free_to_file=len(new-old)-stats['free_to_file'],
                         identical_bytes_file_to_free=len(old-new)-stats['file_to_free'])
            extra.update(version='A011-R12' if profiles else 'A011-R13',unchanged_file_chains=len(stock)-len(moved),
                         more_extents=sum(x['extents'][1]>x['extents'][0] for x in moved),
                         fewer_extents=sum(x['extents'][1]<x['extents'][0] for x in moved))
    return dict(**extra,physical=False,phase='restore-applied',receipts=pins,stock_members=len(stock),
                equal_media_runs=am['runs']==bm['runs'],extents=[am['extents'],bm['extents']],
                same_directory_clusters=ad==bd,changed_sectors=sum(stats.values()),classes=stats,entry_fields=fields)


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--repeat':
        print(json.dumps(compare(repeat=sys.argv[2]),indent=2))
        sys.exit(0)
    if sys.argv[1:] not in ([],['--r12'],['--profiles'],['--r13']):raise ValueError('fixed PC inputs only')
    print(json.dumps(compare(r12=sys.argv[1:]==['--r12'],profiles=sys.argv[1:]==['--profiles'],r13=sys.argv[1:]==['--r13']),indent=2))
