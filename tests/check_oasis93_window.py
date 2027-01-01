"""Read-only .061 MMC prefixes. Presence of selected records never proves bootability."""
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
import json

from check89_tail import ROOT,RES,FAT,MANAGER,records
from check_oasis93_retention import PyFatBytesIOFS,START,read_disk,lab,RUN,UP,SEED,receipt,ORDER
from check_oasis93_side import RADIO,SIDE
from check_oasis93_stage import BACK


class Match:
    """Track regions of the endpoint bodies, both FATs and short-name records.

    No positive inference for intermediate VFAT names, parent reachability,
    executable dependencies, caches or behavior after a power cut.
    """
    def __init__(self):
        self.parts=defaultdict(list)
        self.missing=set()

    def track(self,name,sector,start,want,initial):
        assert 0<=start<start+len(want)<=512
        end=start+len(want)
        key=sector,start,name
        self.parts[sector].append((name,start,end,bytes(want)))
        if initial[sector*512+start:sector*512+end]!=want:
            self.missing.add(key)

    def add(self,name,volume,initial,fs,path,expected):
        p,=[p for p in fs.walk.files('/') if p.casefold()==path]
        item=fs._get_dir_entry(p)
        short=bytes(item)[-32:]
        assert sha256(fs.readbytes(p)).hexdigest()==expected
        parent=fs._get_dir_entry(p.rsplit('/',1)[0])
        dirs=fs.fs.get_cluster_chain(parent.get_cluster())
        offset,=[j for c in dirs for j in range((ROOT+c-2)*512,(ROOT+c-1)*512,32)
                 if volume[j:j+32]==short]
        # Exclude dates, access and modification times.
        for i,j in ((0,12),(20,22),(26,32)):
            self.track(name,offset//512,offset%512+i,short[i:j],initial)
        remain=item.filesize
        chain=list(fs.fs.get_cluster_chain(item.get_cluster()))
        assert len(chain)==len(set(chain))==(remain+511)//512
        for c in chain:
            lba=ROOT+c-2
            self.track(name,lba,0,volume[lba*512:lba*512+min(remain,512)],initial)
            remain-=min(remain,512)
            first=RES*512+c*4
            assert volume[first:first+4]==volume[first+FAT*512:first+FAT*512+4]
            for base in (RES,RES+FAT):
                self.track(name,base+c//128,4*(c%128),volume[first:first+4],initial)
        assert remain==0

    def write(self,lba,data):
        if not data or len(data)%512:
            raise ValueError('whole sectors required')
        for sector in range(lba,lba+len(data)//512):
            base=(sector-lba)*512
            for name,i,j,want in self.parts.get(sector,()):
                key=sector,i,name
                if data[base+i:base+j]==want:
                    self.missing.discard(key)
                else:
                    self.missing.add(key)


def measure(side):
    if not __debug__ or side not in ('install','restore'):
        raise ValueError('virtual R15 only')
    phase=side+'-applied'
    path=RUN/(phase+'.json')
    assert path.resolve(strict=True)==path
    blob=path.read_bytes()
    history=json.loads(blob)
    item=receipt()
    for key in ('version','profile','physical','pins','rollback_pins'):
        assert history[key]==item[key]
    js=[SEED]+[(RUN/key/'writes.bin',history[key]['pin']) for key in ORDER[:ORDER.index(phase)+1]]
    current=history[phase]
    trace=RUN/phase/'oem.mmc'
    assert all(p.resolve(strict=True)==p for p,_ in js) and trace.resolve(strict=True)==trace
    with lab.hold(lab.STOCK,lab.MEDIA,js),lab.read_share(trace):
        pin=lab.file_hash(trace)
        assert pin==current['tail']['trace']
        before=read_disk(js[:-1])
        final=read_disk(js)
        assert sha256(final).hexdigest()==current['raw']['volume_sha256']
        endpoints=(before,final) if side=='install' else (final,before)
        checks={}
        for (label,root,key),volume in zip((('stock',BACK,'rollback_pins'),('r15',UP,'pins')),endpoints,strict=True):
            index=(root/'installed.json').read_bytes()
            assert sha256(index).hexdigest()==item[key][1]
            hashes=json.loads(index)
            with PyFatBytesIOFS(BytesIO(volume)) as fs:
                for name,p in (('manager',MANAGER),('av',RADIO),('side',SIDE)):
                    if p==SIDE and label=='stock':continue
                    m=checks[label+'_'+name]=Match()
                    m.add(name,volume,before,fs,p,hashes[p])
        events=[]
        def record(index):
            ready=sorted(k for k,v in checks.items() if not v.missing)
            if not events or events[-1]['matching']!=ready:
                events.append(dict(after=index,matching=ready))
        record(0)
        with trace.open('rb') as stream:
            for index,lba,data in records(stream):
                sector=lba-START
                assert 0<=sector<sector+len(data)//512<=524288
                for match in checks.values():
                    match.write(sector,data)
                record(index)
        assert index==current['completion']['commands']
        assert path.read_bytes()==blob and lab.file_hash(trace)==pin
    stock=['stock_av','stock_manager']
    r15=['r15_av','r15_manager','r15_side']
    assert [events[0]['matching'],events[-1]['matching']]==([stock,r15] if side=='install' else [r15,stock])
    missing_manager=[]
    missing_media=[]
    for a,b in zip(events,events[1:]):
        labels=a['matching']
        gap=[a['after'],b['after']-1]
        if 'stock_manager' not in labels and 'r15_manager' not in labels:missing_manager.append(gap)
        if 'r15_av' in labels and 'r15_side' not in labels:missing_media.append(gap)
    return dict(phase=phase,physical=False,release=False,trace=pin,commands=index,events=events,
                removed_marker=current['tail']['deleted'],manager_unmatched=missing_manager,
                r15_av_without_side=missing_media,bootable=None,independent_recovery_proven=False)


if __name__=='__main__':
    import sys
    print(json.dumps(measure(*sys.argv[1:]),indent=2))
