"""Owner proof, not just counts, for the stock installer post-marker requests."""
from contextlib import ExitStack
from hashlib import sha256
from struct import unpack_from
import json
import sys
from check88_order import applied
from check88_live import read_sectors, mount, v, lab
from oasis88_package import DOC
from oasis27_analyze import records

BACKUP='/application/ucomh_new.up'
MANAGER='/application/ucomh_new.exe'
ROOT=12288
RES=3072
FAT=4608


def cluster(slot):
    return unpack_from('<H',slot,20)[0]*65536+unpack_from('<H',slot,26)[0]


def delta(old,new):
    assert len(old)==len(new)==512
    return [i for i in range(512) if old[i]!=new[i]]


def entry(fs,path):
    real,=[p for p in fs.walk.files('/') if p.casefold()==path]
    item=fs._get_dir_entry(real)
    chain=list(fs.fs.get_cluster_chain(item.get_cluster()))
    assert len(chain)==len(set(chain))==(item.filesize+511)//512
    return sha256(fs.readbytes(real)).hexdigest(),chain,bytes(item)[-32:]


def analyze(js,trace_pin):
    journal,pin=js[-1]
    trace=journal.parent/'oem.mmc'
    with ExitStack() as stack:
        stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,js))
        stack.enter_context(lab.read_share(trace))
        assert lab.file_hash(trace)==trace_pin
        image=v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                    stack.enter_context(lab.STOCK.open('rb')))
        parts,data=read_sectors(image,js[:-1])
        start,last=parts[0]['lba']
        def sec(offset):
            assert 0<=offset<=last-start
            if start+offset in data:
                return data[start+offset]
            image.seek((start+offset-lab.DISK_START_LBA)*512)
            raw=image.read(512)
            assert len(raw)==512
            return raw
        with mount(image,parts,data,0) as fs:
            manager,original,_=entry(fs,MANAGER)
        marker,=[i for i in range(0,512,32) if sec(ROOT)[i:i+11]==b'INSTALL A  ']
        previous=None
        post=[]
        with trace.open('rb') as stream:
            for n,lba,raw in records(stream):
                first=lba-start
                assert 0<=first<=first+len(raw)//512-1<=last-start
                if previous is not None:
                    assert len(raw)==512
                    post.append((n,first,raw))
                    continue
                for off in range(0,len(raw),512):
                    data[lba+off//512]=raw[off:off+512]
                if sec(ROOT)[marker]==0xe5:
                    previous=n
        assert previous and post
        mark=cluster(sec(ROOT)[marker:marker+32])
        with mount(image,parts,data,0) as fs:
            digest,chain,short=entry(fs,BACKUP)
            live,current,_=entry(fs,MANAGER)
            folder=next(p for p in fs.walk.dirs('/') if p.casefold()=='/application')
            parent=list(fs.fs.get_cluster_chain(fs._get_dir_entry(folder).get_cluster()))
            assert manager==digest and live!=manager and not (set(chain)&set(current))
            assert mark not in chain and mark not in current
        slots=[]
        for c in parent:
            k=ROOT+c-2
            for j in range(0,512,32):
                if sec(k)[j:j+32]==short:
                    slots.append((k,j))
        (directory,slot),=slots
        expected={c:nxt for c,nxt in zip(chain,chain[1:]+[None],strict=True)}
        expected[mark]=None
        cleared=[set(),set()]
        deleted=False
        steps=[]
        for n,k,raw in post:
            before=sec(k)
            changes=delta(before,raw)
            assert changes
            if k==directory:
                assert not deleted and slot in changes and changes==[slot-32,slot]
                assert all(raw[j]==0xe5 for j in changes)
                assert before[slot-32+11]==0x0f and before[slot-32]==0x41
                assert before[slot:slot+32]==short and cluster(short)==chain[0]
                assert cleared[0]==cleared[1]=={mark}
                deleted=True
                action=dict(owner='manager_backup_directory',lfn=slot-32,short=slot)
            else:
                copy,i=divmod(k-RES,FAT)
                assert copy in (0,1)
                affected=[]
                for idx in sorted({j//4 for j in changes}):
                    c=i*128+idx
                    src=unpack_from('<I',before,4*idx)[0]
                    assert c not in cleared[copy] and c in expected
                    assert src==expected[c] or (expected[c] is None and src>=0xffffff8)
                    assert raw[4*idx:4*idx+4]==bytes(4)
                    assert (c==mark) != deleted
                    affected.append(c)
                cleared[copy].update(affected)
                action=dict(owner='manager_backup' if deleted else 'marker',copy=copy,
                            first=min(affected),last=max(affected),count=len(affected))
            steps.append(dict(cmd=n,sector=k,**action))
            data[start+k]=raw
        assert deleted and cleared[0]==cleared[1]==set(expected)
        final=lab.read_update_journal(journal,parts)
        assert all(data[lba]==b for lba,b in final.items())
        with mount(image,parts,data,0) as fs:
            assert not any(p.casefold() in (BACKUP,'/install.a') for p in fs.walk.files('/'))
            assert entry(fs,MANAGER)[:2]==(live,current)
        return dict(trace=trace_pin,journal=pin,deleted=previous,marker_cluster=mark,
                    backup_sha256=digest,manager_sha256=live,backup_clusters=len(chain),
                    same_chain_as_old_exe=chain==original,steps=steps)


def main():
    if not __debug__:
        raise ValueError('assertions required')
    for edition in ('base','enhanced'):
        for action in ('install','restore'):
            name=edition+'-'+action
            record=json.loads((DOC/'oasis88'/(name+'-window.json')).read_bytes())
            js=applied(edition,action)
            assert js[-1][1]==record['journal']
            proof=analyze(js,record['trace'])
            assert len(proof['steps'])==21
            dest=DOC/'oasis89'/(name+'-tail.json')
            blob=(json.dumps(proof,indent=2)+'\n').encode()
            if dest.exists():
                assert dest.read_bytes()==blob
            else:
                with dest.open('xb') as f: f.write(blob)
            print(name,proof['backup_clusters'],proof['same_chain_as_old_exe'],proof['steps'][2],flush=True)


if __name__=='__main__':
    main()
