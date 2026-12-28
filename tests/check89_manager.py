"""Locate the normal manager path outage in actual virtual OEM MMC requests."""
from contextlib import ExitStack
from hashlib import sha256
import json
from struct import unpack_from
import sys
from check89_tail import (BACKUP,MANAGER,RES,FAT,ROOT,cluster,entry,lab,v,
                          mount,read_sectors,records,DOC)
from check89_cycle import SELECTIVE,factory89

OUT=DOC/'oasis89'


def pair(sector,offset,expected):
    """.061 pairs observed in /Application, including a 13-character LFN."""
    if len(sector)!=512 or not 32<=offset<=480 or offset%32:
        raise ValueError('invalid position')
    a,b=sector[offset-32:offset],sector[offset:offset+32]
    if b[0] in (0,229) or b[11]&0x18 or a[0]!=65 or a[11:13]!=b'\x0f\0' or a[26:28]!=b'\0\0':
        raise ValueError('not an active file pair')
    cs=0
    for byte in b[:11]:cs=(((cs&1)<<7)+(cs>>1)+byte)&255
    name=expected.split('/')[-1]
    raw=(a[1:11]+a[14:26]+a[28:32]).decode('utf-16le')
    if cs!=a[13] or raw.casefold()!=(name if len(name)==13 else name+'\0').casefold():
        raise ValueError('wrong long name or checksum')
    return b


def chain_quality(read,chain):
    expected=[*chain[1:],None]
    output=[]
    for base in (RES,RES+FAT):
        count=0
        for c,n in zip(chain,expected,strict=True):
            value,=unpack_from('<I',read(base+c//128),4*(c%128))
            if (value==n if n is not None else 0xffffff8<=value<=0xfffffff):
                count+=1
        output.append(count)
    return output


def run(key):
    name=key.removesuffix('undo')
    if not __debug__ or name not in SELECTIVE:raise ValueError('private PC run required')
    js,_=factory89(('install' if key==name else 'restore')+'-applied',enhanced=SELECTIVE[name])
    p=js[-1][0].parent/'oem.mmc'
    ref=json.loads((OUT/(key+'-retained.json')).read_bytes())
    with ExitStack() as stack:
        stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,js))
        stack.enter_context(lab.read_share(p))
        assert p.resolve()==p and lab.file_hash(p)==ref['pin'] and ref['journal']==js[-1][1]
        image=v.AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),
                                    stack.enter_context(lab.STOCK.open('rb')))
        parts,data=read_sectors(image,js[:-1])
        start,last=parts[0]['lba']
        assert last-start==524287
        def sec(rel):
            assert 0<=rel<=last-start
            if start+rel not in data:
                image.seek((start+rel-lab.DISK_START_LBA)*512)
                data[start+rel]=image.read(512)
                assert len(data[start+rel])==512
            return data[start+rel]

        def identity(sectors):
            with mount(image,parts,sectors,0) as fs:
                return entry(fs,MANAGER)
        before,old,original=identity(data)
        final=lab.read_update_journal(js[-1][0],parts)
        after,new,committed=identity(data|final)
        assert set(old).isdisjoint(new) and before!=after
        assert unpack_from('<I',original,28)[0]==512*len(old)
        assert unpack_from('<I',committed,28)[0]==512*len(new)
        directory=ROOT+2
        assert pair(sec(directory),224,MANAGER)==original
        tombstone=bytearray(sec(directory)[192:256])
        tombstone[0]=tombstone[32]=229
        ahead=SELECTIVE[name]=='priority' and key==name
        bitmap_first=bool(SELECTIVE[name]) and not ahead
        if ahead:
            with mount(image,parts,data,0) as fs:
                prior_bg=entry(fs,'/application/bgnavi.bmp')
        short,=[i for i in range(0,512,32) if sec(ROOT)[i:i+11]==b'INSTALL A  ']
        rows=[]
        end=None
        with p.open('rb') as f:
            for n,lba,blob in records(f):
                assert start<=lba<=lba+len(blob)//512-1<=last
                for j in range(0,len(blob),512):
                    data[lba+j//512]=blob[j:j+512]
                exe=sec(directory)[224:256]
                if not rows and exe==original:continue
                if not rows:
                    # The old filename disappeared. Prove the old body is
                    # reachable through the backup in the mounted snapshot.
                    with mount(image,parts,data,0) as fs:
                        digest,chain,slot=entry(fs,BACKUP)
                        assert (digest,chain)==(before,old)
                        parent=next(p for p in fs.walk.dirs('/') if p.casefold()=='/application')
                        folder=list(fs.fs.get_cluster_chain(fs._get_dir_entry(parent).get_cluster()))
                        assert len(folder)==2 and ROOT+folder[0]-2==directory
                    up=ROOT+folder[1]-2
                assert sha256(b''.join(sec(ROOT+c-2) for c in old)).hexdigest()==before
                mark=sec(ROOT)[short:short+32]
                assert mark[:11]==b'INSTALL A  ' and mark[28:]==b'\x01\0\0\0'
                m=cluster(mark)
                assert m>=2 and sec(ROOT+m-2)[0]==1 and chain_quality(sec,[m])==[1,1]
                assert pair(sec(up),32,BACKUP)==slot
                assert chain_quality(sec,folder)==[len(folder)]*2
                assert chain_quality(sec,old)==[len(old)]*2
                if exe[0]==229:
                    assert sec(directory)[192:256]==tombstone
                    phase='deleted'
                else:
                    assert pair(sec(directory),224,MANAGER)==exe
                    if not cluster(exe) and exe[28:]==bytes(4):
                        phase='empty'
                        if bitmap_first and rows[-1]['phase']=='deleted':
                            with mount(image,parts,data,0) as fs:
                                bg=entry(fs,'/application/bgnavi.bmp')
                            with mount(image,parts,data|final,0) as fs:
                                assert entry(fs,'/application/bgnavi.bmp')[:2]==bg[:2]
                            # The bitmap must already have both complete FATs.
                            assert chain_quality(sec,bg[1])==[len(bg[1])]*2
                    else:
                        assert exe==committed
                        phase='published'
                links=chain_quality(sec,new)
                body=sha256(b''.join(sec(ROOT+c-2) for c in new)).hexdigest()==after
                if phase=='published':
                    assert body
                    if links==[len(new)]*2:phase='ready'
                rows.append(dict(cmd=n,lba=lba-start,sectors=len(blob)//512,phase=phase,
                                 links=links,body=body))
                if phase=='ready':
                    assert identity(data)==(after,new,committed)
                    end=n
                    break
        assert end
        phases=[r['phase'] for r in rows]
        if not bitmap_first:assert phases.count('deleted')==1
        if ahead:
            # The new manager must already be complete before the old bitmap changes.
            with mount(image,parts,data,0) as fs:
                assert prior_bg==entry(fs,'/application/bgnavi.bmp')
            assert chain_quality(sec,prior_bg[1])==[len(prior_bg[1])]*2
            with mount(image,parts,data|final,0) as fs:
                assert prior_bg[0]!=entry(fs,'/application/bgnavi.bmp')[0]
        assert phases[0]=='deleted' and 'empty' in phases and 'published' in phases
        assert phases==sorted(phases)
        assert all(r['links']!=[len(new)]*2 for r in rows[:-1])
        assert rows[phases.index('published')-1]['body']
        return dict(trace=ref['pin'],journal=ref['journal'],profile=key,old=before,new=after,
                    clusters=len(new),from_cmd=rows[0]['cmd'],first_verified=end,
                    missing=end-rows[0]['cmd'],rows=rows)


if __name__=='__main__':
    for key in sys.argv[1:]:
        report=run(key)
        payload=(json.dumps(report,indent=2)+'\n').encode()
        p=OUT/(key+'-manager.json')
        if p.exists():assert p.read_bytes()==payload
        else:
            with p.open('xb') as out:out.write(payload)
        print(key,report['from_cmd'],report['first_verified'],report['clusters'],flush=True)
