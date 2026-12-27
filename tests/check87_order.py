"""When the real .061 installer removes the marker, what still differs on virtual DiskA?"""
from contextlib import ExitStack
import json
from struct import unpack_from

from check87_live import chain
from check87_cycle import lab,read_sectors,AppPartitionOverlay,mount,read_files,baseline
from oasis27_analyze import records,analyze

TRACES={
    'install-applied':'010ed87a591bde32523baa8df6e79d553ae90b99d9f3880b54d11a69ba592df4',
    'restore-applied':'bc2e208738b5b7859b38d28112912f06d02c03bd1b9a027c51c777e6c2275013',
}

def window(paths,snapshot=None,*,inventory88=None):
    journal,pin=paths[-1]
    folder=journal.parent
    trace=folder/'oem.mmc'
    with ExitStack() as s:
        s.enter_context(lab.hold(lab.STOCK,lab.MEDIA,paths))
        s.enter_context(lab.read_share(trace))
        trace_pin=lab.file_hash(trace)
        if inventory88 is None:
            assert trace_pin==TRACES[folder.name]
        else:
            edition,inventory,pin88=inventory88
            assert trace_pin==pin88 and snapshot is None
            assert edition in ('base','enhanced') and len(inventory)==125
        image=AppPartitionOverlay(s.enter_context(lab.MEDIA.open('rb')),
                                  s.enter_context(lab.STOCK.open('rb')))
        parts,overlay=read_sectors(image,paths[:-1])
        stats=analyze(folder,paths[:-1],full88=inventory88 is not None and edition=='enhanced')
        assert stats['journal']==pin and stats['initial_diff']==0 and stats['trace']==trace_pin
        end=lab.read_update_journal(journal,parts)
        start=parts[0]['lba'][0]
        def initial(lba):
            if lba in overlay:
                return overlay[lba]
            image.seek((lba-lab.DISK_START_LBA)*512)
            data=image.read(512)
            assert len(data)==512
            return data
        bpb=initial(start)
        assert bpb[13]==1 and unpack_from('<I',bpb,44)[0]==2
        root=start+3072+2*4608
        raw=initial(root)
        positions=[i for i in range(0,512,32) if raw[i:i+11]==b'INSTALL A  ']
        pos,=positions
        assert unpack_from('<I',raw,pos+28)[0]==1
        clu=unpack_from('<H',raw,pos+20)[0]*65536+unpack_from('<H',raw,pos+26)[0]
        fat=start+3072+clu//128
        marker=root+clu-2
        assert initial(marker)[:1]==b'\1'
        special={root,fat,fat+4608,marker}
        current={i:initial(i) for i in special}
        def state():
            a=current[root][pos]
            assert a in (ord('I'),0xe5)
            return [a==ord('I')]+[unpack_from('<I',current[j],clu%128*4)[0]&0x0fffffff
                                  for j in (fat,fat+4608)]
        prev=state()
        assert prev[0] and prev[1]==prev[2] and prev[1]>=0xffffff8
        start_state=prev
        changes=[]
        remaining={i for i,v in end.items() if initial(i)!=v}
        active=0
        clean=None
        cut=None
        post=[]
        with trace.open('rb') as f:
            for n,lba,block in records(f):
                for i in range(lba,lba+len(block)//512):
                    piece=block[(i-lba)*512:(i+1-lba)*512]
                    if piece==end[i]:
                        remaining.discard(i)
                    else:
                        remaining.add(i)
                    if i in special:
                        current[i]=piece
                    if cut is not None:
                        post.append(dict(command=n,relative=i-start,
                                         kind='FAT' if i<root else 'data_or_directory',
                                         changed=sum(x!=y for x,y in zip(initial(i),piece,strict=True))))
                    overlay[i]=piece
                now=state()
                if prev[0] and not now[0]:
                    assert cut is None
                    cut=overlay.copy()
                if now!=prev:
                    changes.append(dict(command=n,listed=now[0],fat=now[1:],
                                        pending_sectors=len(remaining),other=len(remaining-special)))
                    prev=now
                if not remaining and clean is None:
                    clean=n
                if not now[0] and remaining:
                    active+=1
        assert not remaining and prev==[False,0,0] and stats['commands']==n
        expected=baseline()['a009_app' if folder.name=='install-applied' else 'stock_app']
        if inventory88 is not None and folder.name=='install-applied':
            expected=inventory
        with mount(image,parts,cut,0) as fs:
            seen=read_files(fs)
            before=baseline()['stock_app' if folder.name=='install-applied' else 'a009_app']
            if inventory88 is not None and folder.name=='restore-applied':
                before=inventory
            backup='/application/ucomh_new.up'
            manager='/application/ucomh_new.exe'
            previous=dict(length=fs.getsize(next(p for p in fs.walk.files() if p.lower()==backup)),
                          sha256=seen[backup].hex(),old=seen[backup].hex()==before[manager]['sha256'],
                          new=seen[backup].hex()==expected[manager]['sha256'])
            mismatches=sorted(k for k in set(expected)|set(seen)
                              if seen.get(k)!=bytes.fromhex(expected.get(k,{}).get('sha256','')))
        assert '/install.a' not in seen and mismatches==[backup]
        assert previous['old'] and not previous['new'] and active==21
        if snapshot is not None:
            if snapshot:
                raise ValueError('need an empty virtual overlay')
            snapshot.update(cut)
        return dict(**stats,entry_offset=pos,initial_state=start_state,changes=changes,
                    first_final_match=clean,absent_before_final=active,
                    after_removal=post,hash_mismatch_at_removal=mismatches,manager_up=previous,
                    scope='Whole virtual controller requests. Not physical power-loss order.')


if __name__=='__main__':
    if not __debug__:
        raise ValueError('assertions required')
    all_paths=chain('after')
    print(json.dumps(dict(install=window(all_paths[:3]),restore=window(all_paths[:6])),indent=2))
