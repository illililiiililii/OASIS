"""R13 failure evidence only. Never use this incomplete menu snapshot as a seed."""
from contextlib import ExitStack
from hashlib import sha256
from struct import unpack_from
from types import SimpleNamespace
import json
import sys

from check_a011_lineage import audit_start,read_receipt,verify_origin,lab,R13,ORDER
from check87_cycle import AppPartitionOverlay,mount,read_files
from check_a011_cold_settle import BASE,COUNT,disk3
from check_a011_user_data import LOG,settings
from av11_cold import PINS

APPLIED='eda23d1731514c0b76099e99d802605beb0a1952e8031f5f53c73c4c0e8efeaa'
REJECTED='e79463ab3be32cdda959e404bf764cfd7987d3be04bd64707d3abc8668be0974'
REPORT='b93deb76ec564e7e53655f9f95e9509297be8c7f01622254f879405b9fc7e801'


def inspect():
    if not __debug__ or sys.argv[1:]:
        raise ValueError('fixed rejected cold snapshot only')
    root,js,proof,_=audit_start('enhanced',R13,'cycle2')
    row,pin=read_receipt(root,'install-applied','enhanced',R13)
    verify_origin(row,proof)
    assert pin==APPLIED
    js.extend((root/k/'writes.bin',row[k]['pin']) for k in ORDER[:2])
    path=root/'install-cold-first-menu-incomplete'
    failed=path/'writes.bin'
    assert all(p.resolve(strict=True)==p for p,_ in js)
    with ExitStack() as stack:
        stack.enter_context(lab.hold(lab.STOCK,lab.MEDIA,js))
        for p,d in [(failed,REJECTED),(path/'report.json',REPORT),(path/'oem.png',PINS['candidate'])]:
            assert p.resolve(strict=True)==p
            stack.enter_context(lab.read_share(p))
            assert lab.file_hash(p)==d
        report=json.loads((path/'report.json').read_bytes())
        assert report['stop']=='guest_stopped' and report['write_scope']=='volatile'
        assert report['usb_storage'] is None and report['disk_write_errors']==0
        assert all(report[k] is None for k in ('error','fault','first_backing_error'))
        writes=report['media']['write_outcomes']
        assert writes==dict(started=3208,completed=3208)
        assert [p['overlay_sectors'] for p in report['internal_partitions']]==[0,0,873]
        image=AppPartitionOverlay(stack.enter_context(lab.MEDIA.open('rb')),stack.enter_context(lab.STOCK.open('rb')))
        parts=lab.disk_partition_ranges(image.read(512))
        prior={}
        for p,_ in js:
            prior.update(lab.read_update_journal(p,parts))
        card=SimpleNamespace(image=image,first_lba=lab.DISK_START_LBA,initial_sectors=prior,overlay={})
        seed=disk3(card)
        assert settings(seed)==520
        with mount(image,parts,prior,2) as fs:
            old=read_files(fs)
        assert len(old)==18 and LOG in old
        card.overlay=lab.read_update_journal(failed,parts)
        assert len(card.overlay)==873 and all(BASE<=k<BASE+COUNT for k in card.overlay)
        rejected=disk3(card)
        assert rejected[32*512:1049*512]==rejected[1049*512:2066*512]
        try:settings(rejected)
        except ValueError as e:
            assert str(e)=='Invalid, shared or cyclic raw DiskA cluster 0'
        else:raise AssertionError('incomplete settings were accepted')
        # No traversal of the rejected log chain. Its directory and both FATs suffice.
        with mount(image,parts,prior|card.overlay,2) as fs:
            paths=list(fs.walk.files('/'))
            assert len(paths)==len(old) and {p.casefold() for p in paths}==old.keys()
            log,=[p for p in paths if p.casefold()==LOG]
            entry=fs._get_dir_entry(log)
            assert entry.filesize==83 and entry.get_cluster()==1307
            values=[unpack_from('<I',rejected,base*512+4*1307)[0] for base in (32,1049)]
            assert values==[0,0]
            assert all(sha256(fs.readbytes(p)).digest()==old[p.casefold()] for p in paths if p!=log)
    return dict(version=R13,cycle=2,physical=False,accepted=False,previous_receipt=pin,
                rejected_journal=REJECTED,rejected_report=REPORT,menu=PINS['candidate'],
                menu_rendered=report['stock_menu']['menu_rendered'],writes=writes,
                overlay=[0,0,873],initial_settings=sha256(seed).hexdigest(),
                final_settings=sha256(rejected).hexdigest(),other_settings_unchanged=17,
                invalid=dict(file=LOG,head=1307,size=83,fat_entries=values))


if __name__=='__main__':print(json.dumps(inspect(),indent=2))
