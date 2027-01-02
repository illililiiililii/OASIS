"""Audit closed, unsuccessful .061 preparation scans. Never continue from a timeout."""
import json
from check_a011_cycle import lab, SEED, HOME, ORDER
from check_a011_user_data import settings, compare, SECTORS
from check87_cycle import AppPartitionOverlay, mount, read_files, read_sectors
from check_oasis93_completion import COLD, RUN
from gates46_resume import stock


def history(previous):
    js=[SEED]
    if previous:
        receipt=RUN/'restore-cold.json'
        assert lab.file_hash(receipt)==COLD
        prior=json.loads(receipt.read_bytes())
        js.extend((RUN/k/'writes.bin',prior[k]['pin']) for k in ORDER)
    return js


def scan(name,previous):
    p=HOME/name/'install-prepared'
    assert p.resolve(strict=True)==p and not (p.parent/'install-prepared.json').exists()
    report=p/'report.json'
    journal=p/'writes.bin'
    trace=p/'progress.jsonl'
    for f in (report,journal,trace):
        assert f.resolve(strict=True)==f and f.is_file()
    pins=tuple(map(lab.file_hash,(report,journal,trace)))
    status=json.loads(report.read_bytes())
    assert status['requested_stage']=='prepared' and status['requested_stage_passed'] is False
    assert status['stop']=='time_limit' and not status['error'] and not status['fault']
    assert not status['first_backing_error'] and status['disk_write_errors']==0
    assert status['staged_usb']['files_verified']==44
    rows=list(map(json.loads,trace.read_bytes().splitlines()))
    first,last=rows[0],rows[-1]
    assert last['guest_ticks']>first['guest_ticks'] and last['usb_read10_commands']>0
    js=history(previous)
    with lab.hold(lab.STOCK,lab.MEDIA,js+[(journal,pins[1])]),lab.MEDIA.open('rb') as m,lab.STOCK.open('rb') as a:
        image=AppPartitionOverlay(m,a)
        parts,data=read_sectors(image,js)
        assert tuple(x['lba'][1]-x['lba'][0]+1 for x in parts)==SECTORS
        start,end=parts[2]['lba']
        changes=lab.read_update_journal(journal,parts)
        assert changes and all(start<=k<=end for k in changes)
        with mount(image,parts,data,0) as fs:
            assert read_files(fs)==stock()
        with mount(image,parts,data,2) as fs:
            before=read_files(fs)
        data.update(changes)
        with mount(image,parts,data,2) as fs:
            after=read_files(fs)
        changed=compare(before,after)
        image.seek((start-lab.DISK_START_LBA)*512)
        disk=bytearray(image.read(SECTORS[2]*512))
        for k,v in data.items():
            if start<=k<=end:
                i=(k-start)*512
                disk[i:i+512]=v
        used=settings(disk)
    assert pins==tuple(map(lab.file_hash,(report,journal,trace)))
    return dict(report=pins[0],journal=pins[1],progress=pins[2],prior=COLD if previous else None,
                stop='time_limit',prepared=False,ticks_sample=last['guest_ticks'],
                usb_reads_sample=last['usb_read10_commands'],stock=119,marker=False,
                app_sectors=0,map_sectors=0,settings_sectors=len(changes),settings_owned=used,
                settings_files=len(after),nonlog_changes=0,changed_log_count=len(changed))


def run():
    if not __debug__:raise ValueError('need checked PC journals')
    samples={'R15_second_3000':('A011-R15-enhanced-cycle2-install-timeout94',True),
             'R16_initial_3000':('A011-R16-enhanced-cycle1-timeout94',False),
             'R15_second_3600':('A011-R15-enhanced-cycle2',True)}
    return dict(scans={k:scan(*v) for k,v in samples.items()},release=False,
                safe_to_resume=False,power_loss_tested=False,physical=False)


if __name__=='__main__':
    print(json.dumps(run(),indent=2))
