"""Offline snapshots of the original A009 PC install. No persistent changes."""
from hashlib import sha256
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))

from gates45_check import baseline
from gates46_return import FOLLOW_ROOT, FOLLOW_JOURNALS, STEPS, lab, EXTRA
from gates46_resume import AppPartitionOverlay, Partition, read_sectors, read_files, mount, MANAGER, NAV
from gates47_results import RB

MARKER='/install.a'


def check():
    if not __debug__:
        raise ValueError('enable assertions')
    ref=baseline()
    target={k:bytes.fromhex(x['sha256']) for k,x in ref['a009_app'].items()}
    stock={k:bytes.fromhex(x['sha256']) for k,x in ref['stock_app'].items()}
    js=[(FOLLOW_ROOT/('cycle-A009/install-'+stage)/'writes.bin',pin)
        for stage,pin in zip(STEPS,FOLLOW_JOURNALS,strict=True)]
    snapshots={}
    with lab.hold(lab.STOCK,lab.MEDIA,js),lab.STOCK.open('rb') as a,lab.MEDIA.open('rb') as m:
        image=AppPartitionOverlay(m,a)
        parts,layer=read_sectors(image,js[:1])
        with mount(image,parts,layer,0) as fs:
            paths={p.casefold():p for p in fs.walk.files('/')}
            assert fs.readbytes(paths[MARKER])==b'\x01'
            assert read_files(fs)==stock|{MARKER:sha256(b'\x01').digest()}
            snapshots['prepared']=dict(marker=True,stock=len(stock),missing_a009=len(EXTRA))
        _,data=read_sectors(image,js)
        with mount(image,parts,data,0) as fs:
            actual=read_files(fs)
            assert actual==target and MARKER not in actual
            paths={p.casefold():p for p in fs.walk.files('/')}
            loc={}
            for key in [MANAGER,NAV,RB,*sorted(EXTRA)]:
                e=fs._get_dir_entry(paths[key])
                loc[key]=parts[0]['lba'][0]+fs.fs.get_data_cluster_address(e.get_cluster())//512
        assert len(set(loc.values()))==7
        part=Partition(image,parts[0]['lba'],data)
        before=Partition(image,parts[0]['lba'],layer)
        assert part.sector(loc[RB])==before.sector(loc[RB])
        # Lost first data sector after the directory entry became visible.
        # Use actual old data if different, else simulate one-bit corruption.
        mismatches=[]
        for key,lba in loc.items():
            good=part.sector(lba)
            if key!=RB:
                assert good[:2]==b'MZ'
            stale=before.sector(lba)
            bad=stale if good!=stale else bytes([good[0]^1])+good[1:]
            changed=data.copy()
            changed[lba]=bad
            with mount(image,parts,changed,0) as fs:
                assert not fs.exists(MARKER)
                assert fs.getsize(paths[key])==ref['a009_app'][key]['bytes']
                assert sha256(fs.readbytes(paths[key])).digest()!=target[key]
            mismatches.append(dict(path=key,marker=False,size_ok=True,hash_ok=False,
                                   stale_sector=good!=stale))
            assert part.sector(lba)==good
        snapshots['after']=dict(files=len(actual),mutation_cases=mismatches)
        with mount(image,parts,data,0) as fs:
            assert read_files(fs)==target
    return dict(snapshots=snapshots,origin='immutable-PC-journals',physical_power_cut=False,
                recovery_demonstrated=False,installation='HOLD')


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
