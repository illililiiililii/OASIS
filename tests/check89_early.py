"""Prove what the .061 [del] stage releases before APP replacement, both FATs."""
import json
from check89_tail import (entry, read_sectors, mount, v, lab, ExitStack, ROOT, RES, FAT,
                          records, delta, unpack_from, cluster)
from oasis88_package import OWNED, DOC
from oasis29_interlock import WORDS, START


def plan(js,expected):
    with ExitStack() as stack:
        stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,js))
        image=v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                    stack.enter_context(lab.STOCK.open('rb')))
        parts,data=read_sectors(image,js)
        assert parts[0]['lba'][0]==START
        def sec(k):
            if START+k in data:return data[START+k]
            image.seek((START+k-lab.DISK_START_LBA)*512)
            raw=image.read(512)
            assert len(raw)==512
            return raw
        with mount(image,parts,data,0) as fs:
            folder,=[p for p in fs.walk.dirs('/') if p.casefold()=='/application/navi']
            parent=list(fs.fs.get_cluster_chain(fs._get_dir_entry(folder).get_cluster()))
            entries={p:entry(fs,p) for p in sorted(OWNED)}
        result={}
        for name,(digest,chain,slot) in entries.items():
            assert digest==expected[name] and chain
            place,=[(k,j) for c in parent for k in [ROOT+c-2]
                    for j in range(0,512,32) if sec(k)[j:j+32]==slot]
            result[name]=dict(position=place,entry=slot.hex(),chain=chain)
        fat={RES+c//128 for r in result.values() for c in r['chain']}
        assert all(sec(k)==sec(k+FAT) for k in fat)
        idx,=[i for i in range(0,512,32) if sec(ROOT)[i:i+11]==b'INSTALL A  ']
        marker=cluster(sec(ROOT)[idx:idx+32])
        assert marker>=2 and sec(ROOT)[idx+28:idx+32]==b'\1\0\0\0'
        off=RES+marker//128
        assert off not in fat and sec(off)==sec(off+FAT) and sec(ROOT+marker-2)[0]==1
        return dict(owners=result,marker=marker,slot=idx,root=sec(ROOT).hex(),fat=sec(off).hex(),initial={str(k):sec(k).hex() for k in sorted(fat|{ROOT+c-2 for c in parent})})


def check_pair(name,sector,offset):
    """These six .061 installer-created names have exactly one VFAT slot."""
    if offset<32 or offset>480 or offset%32 or len(sector)!=512:
        raise ValueError('split or invalid owned name')
    long=sector[offset-32:offset]
    short=sector[offset:offset+32]
    checksum=0
    for value in short[:11]:
        checksum=(((checksum&1)<<7)+(checksum>>1)+value)&255
    payload=long[1:11]+long[14:26]+long[28:32]
    expected=(name.rsplit('/',1)[1]+'\0').encode('utf-16le')
    if (long[0]!=0x41 or long[11:14]!=bytes((15,0,checksum)) or
            long[26:28]!=b'\0\0' or payload!=expected.ljust(26,b'\xff')):
        raise ValueError('wrong long name, slot or short-name checksum')


class Release:
    """Require the complete adjacent deletion/FAT prefix before the first APP data."""
    def __init__(self,proof):
        self.owners=proof['owners']
        assert __debug__ and set(self.owners)==OWNED
        self.raw={int(k):bytes.fromhex(v) for k,v in proof['initial'].items()}
        self.raw.update({k+FAT:r for k,r in self.raw.items() if RES<=k<RES+FAT})
        self.left=set(self.owners)
        self.n=0
        self.pending=[set(),set()]
        self.report={}
        self.complete=False
        self.index=proof['slot']
        self.marker=proof['marker']
        self.root=bytes.fromhex(proof['root'])
        self.fat=bytes.fromhex(proof['fat'])
        self.released=None

    def confirm(self,k,raw):
        self.n+=1
        if self.complete:return
        if len(raw)!=512:raise ValueError('early multi-sector write',self.n)
        if self.n<=7:
            fat=RES+self.marker//128
            seq=(ROOT,fat,fat+FAT,ROOT+self.marker-2,ROOT,fat,fat+FAT)
            if k!=seq[self.n-1] or k in self.raw:
                raise ValueError('unexpected preparatory write',self.n,k)
            if k==ROOT:
                i=self.index
                assert raw[:i]==self.root[:i] and raw[i+32:]==self.root[i+32:]
                assert raw[i:i+11]==b'INSTALL A  ' and cluster(raw[i:i+32])==self.marker
                assert unpack_from('<I',raw,i+28)[0]==int(self.n==5)
            elif self.n==4:
                assert raw[0]==1
            else:
                idx=self.marker%128
                assert all(a==b if j!=idx else (a&0xfffffff)>=0xffffff8 and
                           (b==0 if self.n<=3 else (b&0xfffffff)>=0xffffff8)
                           for j,(a,b) in enumerate(zip(WORDS.unpack(self.fat),WORDS.unpack(raw),strict=True)))
            return
        if k not in self.raw:raise ValueError('unexpected early sector',self.n,k)
        old=self.raw[k]
        if k>=ROOT:
            if any(self.pending):raise ValueError('incomplete FAT pair',self.n)
            changes=delta(old,raw)
            keys=[p for p in self.left if self.owners[p]['position'][0]==k and self.owners[p]['position'][1] in changes]
            if len(keys)!=1:raise ValueError('unknown deletion',self.n)
            self.member=keys[0]
            rec=self.owners[self.member]
            _,i=rec['position']
            assert old[i:i+32].hex()==rec['entry']
            check_pair(self.member,old,i)
            if changes!=[i-32,i] or raw[i-32]!=0xe5 or raw[i]!=0xe5:
                raise ValueError('wrong VFAT deletion pair',self.n)
            self.pending=[set(rec['chain']) for _ in range(2)]
            self.report[self.member]=dict(delete=self.n,clusters=len(rec['chain']))
            self.left.remove(self.member)
        else:
            copy,sector=divmod(k-RES,FAT)
            assert copy in (0,1)
            keys=set()
            for i,(a,b) in enumerate(zip(WORDS.unpack(old),WORDS.unpack(raw),strict=True)):
                if a!=b:
                    if not a or b:raise ValueError('not a free',self.n)
                    keys.add(128*sector+i)
            if not keys or not keys<=self.pending[copy]:raise ValueError('unowned free',self.n,k)
            self.pending[copy]-=keys
            if not self.pending[copy]:self.report[self.member]['fat'+str(copy+1)]=self.n
        self.raw[k]=raw
        self.complete=not self.left and not any(self.pending)
        if self.complete:self.released=self.n


def audit(kind):
    from check89_cycle import source
    from check88_live import expected
    root=DOC/'oasis89'
    old=json.loads((root/('normal-'+kind+'.json')).read_bytes())
    js,_=source(kind)
    assert [h for p,h in js]==old['pins']
    proof=plan(js[:-2],{k:v.hex() for k,v in expected(kind).items()})
    seq=[]
    gate=Release(proof)
    f=js[-2][0].parent/'oem.mmc'
    with lab.read_share(f):
        assert lab.file_hash(f)==old['tail']['trace']
        with f.open('rb') as stream:
            for _,lba,raw in records(stream):
                seq.append((lba-START,raw))
                gate.confirm(*seq[-1])
                if gate.complete:break
    assert gate.complete
    # Every missing write, early data and every duplicated FAT half must fail
    # before APP data could be accepted. Work on in-memory traces exclusively.
    def rejects(ops):
        probe=Release(proof)
        try:
            for op in ops:
                probe.confirm(*op)
        except (AssertionError,ValueError):
            return True
        return not probe.complete
    unexpected=(ROOT+1,bytes(512))
    for i,item in enumerate(seq):
        assert rejects(seq[:i]+seq[i+1:]+[unexpected]),('removed',i)
        assert rejects(seq[:i]+[unexpected]+seq[i:]),('premature',i)
        if RES<=item[0]<ROOT and i+1<len(seq):
            assert rejects(seq[:i]+[item]+seq[i:]),('duplicate',i)
    # A misplaced deletion could previously consume another upcoming
    # member's long-name entry early, then pass its short name on its own.
    for i,op in enumerate(seq):
        if i<7 or op[0]<ROOT:continue
        k,post=op
        before=next(data for lba,data in
                    reversed([(k,bytes.fromhex(proof['initial'][str(k)]))]+seq[:i]) if lba==k)
        first,last=delta(before,post)
        assert last==first+32
        for off in [first]+[j for j in range(0,first,32) if post[j]==65 and post[j+11]==15]:
            corrupt=bytearray(post)
            corrupt[off]=before[off] if off==first else 0xe5
            assert rejects(seq[:i]+[(k,bytes(corrupt))]+seq[i+1:]),('long-name',i,off)
    return dict(trace=old['tail']['trace'],until=gate.n,events=gate.report)


if __name__=='__main__':
    for kind in ('base','enhanced'):
        r=audit(kind)
        print(kind,r['until'],sum(i['clusters'] for i in r['events'].values()))
        f=DOC/'oasis89'/('release-'+kind+'.json')
        raw=(json.dumps(r,indent=2)+'\n').encode()
        if f.exists():assert f.read_bytes()==raw
        else:
            with f.open('xb') as o:o.write(raw)
