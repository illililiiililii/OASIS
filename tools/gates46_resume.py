"""Isolated post-FAULT experiment. Only synthetic data and disposable RAM journals."""
from hashlib import sha256
from struct import pack
from view_gd13my import AppPartitionOverlay
import json
import sys
from gates46_return import (baseline, setup, lab, ROOT, HOME, read_disk, snapshot)
from oasis32_view import PyFatBytesIOFS, Partition

# Inert file-preservation probes. Never import or generate any credential.
PROBES={'/application/navi/i30-aare-client.pem':b'not a certificate 46',
        '/application/navi/i30-aare-client-key.pem':b'not a key 46'}
OPTIONS={'/i30-aa-accel.opt':b'D','/i30-aa-usb-audio.opt':b''}
NAV='/application/navi/gddnavi.exe'
MANAGER='/application/ucomh_new.exe'


def mount(image,parts,changes,index,writable=False):
    return PyFatBytesIOFS(Partition(image,parts[index]['lba'],changes,writable))


def read_sectors(image,journals):
    image.seek(0)
    parts=lab.disk_partition_ranges(image.read(512))
    sectors={}
    for p,h in journals:
        assert lab.file_hash(p)==h
        sectors.update(lab.read_update_journal(p,parts))
    return parts,sectors


def read_files(fs):
    files=list(fs.walk.files('/'))
    data={p.casefold():sha256(fs.readbytes(p)).digest() for p in files}
    assert len(data)==len(files)
    return data


def stock():
    return {p:bytes.fromhex(x['sha256']) for p,x in baseline()['stock_app'].items()}


def fault_fixture(seed,out):
    # Same closed DiskA as OASIS 45 absent1. No format, marker addition or removal.
    prev=HOME.parent/'astra45/absent1'
    assert (prev/'writes.bin').stat().st_size==0
    report=json.loads((prev/'report.json').read_bytes())
    assert 'resume_fault' in report['native_ucomh'] and not any(p['overlay_sectors'] for p in report['internal_partitions'])
    with lab.hold(lab.STOCK,lab.MEDIA,seed),lab.STOCK.open('rb') as a,lab.MEDIA.open('rb') as m:
        image=AppPartitionOverlay(m,a)
        parts,data=read_sectors(image,seed)
        changes=data.copy()
        with mount(image,parts,data,0) as fs:
            assert fs.exists('/install.a')
            paths={p.casefold():p for p in fs.walk.files('/')}
            marker=fs.readbytes(paths['/install.a'])
            expected=stock()
            expected['/install.a']=sha256(marker).digest()
            assert len(marker)==1 and read_files(fs)==expected
            entry=fs._get_dir_entry(paths[NAV])
            lba=parts[0]['lba'][0]+fs.fs.get_data_cluster_address(entry.get_cluster())//512
        for index,probes in ((0,PROBES),(2,OPTIONS)):
            with mount(image,parts,changes,index,True) as fs:
                for p,b in probes.items():
                    path=p.replace('/application/navi/','/Application/NAVI/')
                    assert not fs.exists(path)
                    fs.writebytes(path,b)
        original=Partition(image,parts[0]['lba'],changes).sector(lba)
        assert original.startswith(b'MZ')
        changes[lba]=bytes(2)+original[2:]
        with mount(image,parts,changes,0) as fs:
            modified=read_files(fs)
            assert modified[NAV]!=expected[NAV] and modified[MANAGER]==expected[MANAGER]
            assert modified==expected|{NAV:modified[NAV]}|{p:sha256(b).digest() for p,b in PROBES.items()}
        with out.open('xb') as f:
            for block,raw in sorted(changes.items()):
                if raw!=data.get(block):
                    f.write(pack('<I',block)+raw)
        print('Marker preserved. Synthetic seed',lab.file_hash(out),flush=True)


def check(journals):
    expected=stock()|{p:sha256(b).digest() for p,b in PROBES.items()}
    with lab.hold(lab.STOCK,lab.MEDIA,journals),lab.STOCK.open('rb') as a,lab.MEDIA.open('rb') as m:
        image=AppPartitionOverlay(m,a)
        parts,data=read_sectors(image,journals)
        with mount(image,parts,data,2) as fs:
            table=read_files(fs)
            assert all(table[path]==sha256(val).digest() for path,val in OPTIONS.items())
        return snapshot(read_disk(journals),'rollback',expected,{})


def run(name):
    assert name.isalnum()
    journals=setup()[:1]
    lab.RUN=HOME/name
    lab.RUN.mkdir()
    patch=lab.RUN/'synthetic.bin'
    fault_fixture(journals,patch)
    journals.append((patch,lab.file_hash(patch)))
    for stage in ('applied','cold'):
        label='resume-'+stage
        lab.phase(label,journals,None if stage=='cold' else stage,ROOT,restore=True)
        result=check(journals)
        (lab.RUN/(label+'.json')).write_text(json.dumps(result,indent=2))
        print(label,result['members'],flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError()
    run(*sys.argv[1:])
