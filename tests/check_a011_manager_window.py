"""Observe the manager and its backup during R13 menu operations. No writes or boot."""
from check_a011_lineage import read_receipt,R13,HOME,ORDER,SEED,R13_RETURN,lab
from check89_tail import ROOT,records,cluster,RES,FAT
from check_a011_cycle import read_disk
from oasis29_interlock import START
from hashlib import sha256
from struct import unpack_from
from contextlib import ExitStack
import sys,json

def sources(side,stack):
    if not __debug__ or side not in ('install','restore'):
        raise ValueError('fixed virtual menu phase only')
    root=HOME/(R13+'-enhanced-cycle1')
    report,pin=read_receipt(root,'restore-cold','enhanced',R13)
    assert pin==R13_RETURN
    phase=side+'-applied'
    applied=report[phase]
    tail=applied['tail']
    js=[SEED]+[(root/k/'writes.bin',report[k]['pin']) for k in ORDER[:ORDER.index(phase)+1]]
    trace=root/phase/'oem.mmc'
    assert all(p.resolve(strict=True)==p for p,_ in js) and trace.resolve(strict=True)==trace
    stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,js))
    stack.enter_context(lab.read_share(trace))
    assert lab.file_hash(trace)==tail['trace']
    assert applied['pin']==tail['journal'] and tail['same_chain_as_old_exe']
    return read_disk(js[:-1]),trace,tail,applied['raw']['volume_sha256']


def filename(long_name,item):
    if long_name[0]!=0x41 or long_name[11:13]!=b'\x0f\0' or long_name[26:28]!=bytes(2):
        raise ValueError('unexpected long name slot')
    checksum=0
    for b in item[:11]:
        checksum=(((checksum&1)<<7)+(checksum>>1)+b)&255
    if checksum!=long_name[13]:raise ValueError('directory name checksum mismatch')
    data=long_name[1:11]+long_name[14:26]+long_name[28:32]
    return data.decode('utf-16-le').split('\0',1)[0].casefold()


def sector(disk,index):
    return disk[index*512:(index+1)*512]


def slot(disk,index,i,name):
    raw=sector(disk,index)
    s=raw[32*i:32*i+32]
    if s[0] in (0,229):return None
    if filename(raw[32*i-32:32*i],s)!=name:
        raise ValueError('wrong entry at reviewed position')
    return cluster(s),unpack_from('<I',s,28)[0]


def fat(disk,base,k):
    return unpack_from('<I',disk,base*512+4*k)[0]&0xfffffff


def contiguous(disk,base,head,n):
    if not (2<=head<head+n<=512002):return False
    return (fat(disk,base,head+n-1)>=0xffffff8 and
            all(fat(disk,base,k)==k+1 for k in range(head,head+n-1)))


def extents(entry):
    """Pin observed split chains. links_and_bytes checks both FATs at every hop."""
    if entry==(1510,496128):
        # R17 after its first normal restoration. Three sectors are off the main run.
        return ((1510,966),(11480,3))
    if entry==(167551,496128):
        return ((167551,28),(167647,941))
    head,size=entry
    return ((head,size//512),)


def links_and_bytes(disk,entry):
    head,size=entry
    runs=extents(entry)
    if not runs or head!=runs[0][0] or sum(n for _,n in runs)*512!=size:
        raise ValueError('wrong manager size')
    chunks=[]
    used=set()
    for i,(first,n) in enumerate(runs):
        if not 2<=first<first+n<=512002 or any(k in used for k in range(first,first+n)):
            return None
        used.update(range(first,first+n))
        for base in (RES,RES+FAT):
            if any(fat(disk,base,k)!=k+1 for k in range(first,first+n-1)):
                return None
            last=fat(disk,base,first+n-1)
            if (last!=runs[i+1][0] if i+1<len(runs) else last<0xffffff8):
                return None
        start=(ROOT+first-2)*512
        part=memoryview(disk)[start:start+512*n]
        if len(part)!=512*n:
            return None
        chunks.append(part)
    return b''.join(chunks)


def image(disk,entry,tail):
    if entry is None:return 'absent'
    head,size=entry
    if (head,size)==(0,0):return 'empty'
    if not head or size not in (495104,496128):return 'incomplete'
    payload=links_and_bytes(disk,entry)
    if payload is None:return 'unconfirmed-chain'
    digest=sha256(payload).hexdigest()
    if digest==tail['backup_sha256']:return 'old'
    if digest==tail['manager_sha256']:return 'new'
    return 'unconfirmed-bytes'


def inspect(disk,tail,previous):
    if slot(disk,ROOT,4,'application')!=(4,0):raise ValueError('not the stock APP directory')
    pin=tail['marker_cluster']
    marker=slot(disk,ROOT,8,'install.a')
    if marker not in (None,(pin,1),(pin,0)):raise ValueError('different marker')
    marker_size=marker[1] if marker else None
    marker_byte=sector(disk,ROOT+pin-2)[0] if marker_size else None
    heads=[fat(disk,f,4) for f in (RES,RES+FAT)]
    if any(n!=322421 and n<0xffffff8 for n in heads):raise ValueError('unknown APP directory chain')
    linked=sum(n==322421 and fat(disk,f,322421)>=0xffffff8
               for n,f in zip(heads,(RES,RES+FAT),strict=True))
    exe=slot(disk,ROOT+2,7,'ucomh_new.exe')
    up=slot(disk,ROOT+322421-2,1,'ucomh_new.up') if linked else None
    if up and up!=previous:
        raise ValueError('unexpected manager backup extent')
    return dict(marker=marker is not None,marker_size=marker_size,marker_byte=marker_byte,dir_links=linked,exe=image(disk,exe,tail),
                backup='one-directory-link' if linked==1 else image(disk,up,tail),
                same_entry_chain=linked==2 and up is not None and up==exe)


def exposure(changes):
    """Count completed virtual commands, never infer wall time or boot recovery."""
    if any(a['last']+1!=b['first'] for a,b in zip(changes,changes[1:])):
        raise ValueError('unobserved interval')
    transient=[c for c in changes if c['exe'] not in ('old','new')]
    shared=[c for c in changes if c['same_entry_chain']]
    if (len(shared)!=1 or not transient or shared[0]['last']+1!=transient[0]['first'] or
            any(c['marker_size']!=1 or c['marker_byte']!=1 or c['dir_links']!=2 or
                c['backup']!='old' for c in shared+transient)):
        raise ValueError('unconfirmed staging interval')
    first,last=transient[0]['first'],transient[-1]['last']
    if (sum(c['last']-c['first']+1 for c in transient)!=last-first+1 or
            [c['exe'] for c in changes if c['first']==last+1]!=['new']):
        raise ValueError('noncontiguous replacement')
    return dict(first=first,last=last,commands=last-first+1,
                first_valid_replacement=last+1,previous_chain_shared_at=shared[0]['last'],
                independent_backup=False)


def check(side):
    with ExitStack() as stack:
        disk,trace,tail,expected=sources(side,stack)
        initial=slot(disk,ROOT+2,7,'ucomh_new.exe')
        assert initial==((1509,495104) if side=='install' else (323923,496128))
        heads=[initial,(323923,496128) if side=='install' else (242317,495104)]
        return replay(side,disk,trace,tail,expected,heads)


def replay(side,disk,trace,tail,expected,heads):
    initial,new=heads
    if (initial!=slot(disk,ROOT+2,7,'ucomh_new.exe') or image(disk,initial,tail)!='old' or
            new[1]!=(496128 if side=='install' else 495104) or
            any(not 2<=k<k+n<=512002 for k,n in extents(new)) or
            any(a<b+m and b<a+n for a,n in extents(initial) for b,m in extents(new))):
        raise ValueError('unconfirmed or overlapping manager placements')
    ranges=[run for entry in heads for run in extents(entry)]
    watched={ROOT,ROOT+2,ROOT+322421-2,ROOT+tail['marker_cluster']-2}
    for base in (RES,RES+FAT):
        watched.update((base,base+322421//128))
        for head,n in ranges:
            watched.update(range(base+head//128,base+(head+n-1)//128+1))
    windows=[(ROOT+h-2,ROOT+h-2+n) for h,n in ranges]
    changes=[dict(first=0,**inspect(disk,tail,initial))]
    assert changes[0]['exe']=='old' and changes[0]['backup']=='absent'
    with trace.open('rb') as stream:
        for n,lba,data in records(stream):
            a=lba-START
            b=a+len(data)//512
            assert 0<=a<b<=524288
            disk[a*512:b*512]=data
            if not (any(a<=s<b for s in watched) or any(a<t and s<b for s,t in windows)):continue
            exe=slot(disk,ROOT+2,7,'ucomh_new.exe')
            assert exe in [None,(0,0),*heads]
            current=inspect(disk,tail,initial)
            assert current['marker']==(n<tail['deleted'])
            if 1<=n<5:assert current['marker_size']==0
            elif n<tail['deleted']:assert current['marker_size']==1
            if any(changes[-1][k]!=v for k,v in current.items()):
                changes[-1]['last']=n-1
                changes.append(dict(first=n,**current))
    changes[-1]['last']=n
    assert n==tail['steps'][-1]['cmd'] and sha256(disk).hexdigest()==expected
    assert changes[-1]['exe']=='new' and changes[-1]['backup']=='absent'
    assert all(c['marker_byte']==1 for c in changes if c['marker_size'])
    return dict(side=side,trace=tail['trace'],final=expected,commands=n,
                window=exposure(changes),changes=changes)


def run():
    if not __debug__ or sys.argv[1:]:raise ValueError('offline R13 cycle1 only')
    trials=[check(s) for s in ('install','restore')]
    return dict(version=R13,receipt=R13_RETURN,physical=False,boot_verified=False,
                scope='whole virtual MMC command boundaries, manager entries only',trials=trials)


if __name__=='__main__':print(json.dumps(run(),indent=2))
