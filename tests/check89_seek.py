"""Tie raw guest MMC requests to FAT indices and the exact bytes of the camera artwork."""
from pathlib import Path
import json
from struct import unpack_from
from hashlib import sha256
from check89_live import ROOT,lab,A011_ENHANCED
from oasis88_package import DOC,load,app_files,directory,TARGET
from oasis89_hot import reorder
from retheme_gd13my_gcf import index_layout


def correlate(tag):
    if not __debug__ or not tag.isalnum() or not tag.startswith('compare89'):
        raise ValueError('tag or assertions')
    proof=json.loads((DOC/'oasis89'/(tag+'.json')).read_bytes())
    return match_trace(ROOT/tag,proof)


def match_trace(folder,proof):
    """Use a freshly verified camera trace without writing the historical report."""
    if not __debug__ or folder.parent!=ROOT or not folder.name.isalnum() or not folder.name.startswith('compare89'):
        raise ValueError('fixture or assertions')
    read=lambda n:json.loads((folder/(n+'.json')).read_bytes())
    meta=read('input89')
    assert proof['hash']==sha256((folder/'rear86.jsonl').read_bytes()).hexdigest()
    assert proof['full'] and proof['profile']==meta['profile'] and proof['mode']==meta['mode']
    t=proof['request']
    reads=[(s-t,lba,n,k,cpu) for s,lba,n,k,cpu in read('mmc89') if t<=s<t+proof['full']['tick']]
    start=lab.DISK_START_LBA+2048
    fat1=start+3072
    fat2=fat1+4608
    rb={}
    for a,count in meta['runs']:
        for i in range(count):
            lba=start+12288+a-2+i
            assert lba not in rb
            rb[lba]=len(rb)
    slim=meta['profile']=='slim89'
    side93=meta['profile'] in ('a011r15-enhanced','a011r16-enhanced','a011r17-enhanced')
    assert len(rb)==(33498 if side93 else (9473084+511)//512 if slim else 152767)
    version='enhanced' if meta['profile']=='enhanced' else 'full119'
    from oasis88_package import rear89_root
    root=rear89_root() if meta['profile'] in ('rear89','select89','first89') else directory(version)
    if slim:
        from check89_slim import UP,COMPACT
        root=UP
    if side93:
        from check_oasis93_stage import UP,PINS as PAIR,read as load_pair93
        from check_oasis93_side import SIDE,MEDIA
        assert meta['mode']=='original'
        if meta['profile']=='a011r17-enhanced':
            from check_oasis95_stage import UP,PINS as PAIR
        elif meta['profile']=='a011r16-enhanced':
            from check_oasis94_stage import UP,PINS as PAIR
        if meta['layout_proof'] is not None:
            from check_oasis94_cow import check_meta
            check_meta(meta,folder)
        body,=[x for n,x in app_files(*load_pair93(UP/'USB/GD13MY',PAIR[0])) if n.casefold()==SIDE]
        assert sha256(body).hexdigest()==MEDIA
    elif meta['profile'] in A011_ENHANCED:
        from check_a011_camera import enhanced_media,revision
        assert meta['mode']=='original' and meta['layout_proof'] is None
        body=enhanced_media(revision(meta['profile']))
    else:
        body=next(x for n,x in app_files(*load(root/'USB/GD13MY')) if n.casefold()==TARGET)
    if slim:assert len(body)==9473084 and sha256(body).hexdigest()==COMPACT
    if meta['profile'] in ('rear89','select89','first89'):
        from oasis89_hot import REORDERED89
        assert sha256(body).hexdigest()==REORDERED89
    if meta['mode'] in ('hot','front','boot','media95'):
        from check89_layout import av_order
        body=reorder(body,meta['layout_proof']['source'],prefix=av_order(meta['mode']))
        if 'notice178' in meta['layout_proof']:
            from oasis92_notice import opaque,MEDIA95,PINS
            assert meta['layout_proof']['notice178']==MEDIA95 and meta['mode']=='media95'
            assert sha256(body).hexdigest()==MEDIA95 and meta['layout_proof']['result']==PINS[MEDIA95]
            body=opaque(body)
        assert sha256(body).hexdigest()==meta['layout_proof']['result']
    if meta['mode']=='compact':
        from check89_artsize import pair
        from check89_loader import PACK
        from oasis89_native_gcf import native
        before,after=pair()
        assert body==after and sha256(body).hexdigest()==meta['layout_proof']['source']
        packed,_=native(before,after)
        assert sha256(packed).hexdigest()==PACK==meta['layout_proof']['encoded_sha']
        body=packed.ljust(len(body),b'\0')
        assert sha256(body).hexdigest()==meta['layout_proof']['result']
    index,count,head,_=index_layout(body)
    assert count==675
    hot={}
    for i in (177,178,674):
        off=head+unpack_from('<I',body,index+20*i+16)[0]
        assert body[off:off+3]==b'RC\1'
        end=off+7+unpack_from('<I',body,off+3)[0]
        assert end<=len(body)
        hot[i]=dict(offset=off,length=end-off,sha256=sha256(body[off:end]).hexdigest(),
                    first=off//512,last=(end-1)//512,hits=[])
    scans=[]
    seen=set()
    for tick,block,n,k,cpu in reads:
        assert n>0 and k==sum(i in rb for i in range(block,block+n))
        for i in range(block,block+n):
            if i in rb:
                q=rb[i]
                seen.add(q)
                for r in hot.values():
                    if r['first']<=q<=r['last']:
                        r['hits'].append(tick)
            if fat1<=i<fat2+4608:
                if scans and scans[-1]['last']+1==i-fat1:
                    scans[-1].update(last=i-fat1,end=tick)
                else:
                    scans.append(dict(first=i-fat1,last=i-fat1,start=tick,end=tick))
    for r in hot.values():
        hits=r.pop('hits')
        r['request_span']=[min(hits),max(hits)] if hits else None
        r['observed_sectors']=sum(k in seen for k in range(r['first'],r['last']+1))
    before=sum(n for _,_,n,_,_ in reads)
    return dict(profile=meta['profile'],mode=meta['mode'],run_count=len(meta['runs']),
                input=proof['input'],ticks=proof['full']['tick'],first=proof['full']['seq'],
                requests=len(reads),sectors=before,rb_sectors=sum(k for _,_,_,k,_ in reads),
                mmc_host_ns=sum(h for *_,h in reads),FAT=scans,
                fat_reads=sum(e['last']-e['first']+1 for e in scans),records=hot)


if __name__=='__main__':
    import sys
    for tag in sys.argv[1:]:
        d=correlate(tag)
        b=(json.dumps(d,indent=2)+'\n').encode()
        p=DOC/'oasis89'/(tag+'-seek.json')
        if p.exists():
            assert p.read_bytes()==b
        else:
            with p.open('xb') as f:f.write(b)
        print(tag,d['requests'],d['fat_reads'],d['records'][674],flush=True)
