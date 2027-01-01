"""Independent completion barrier for R14 virtual menu receipts, never a power-off signal."""
import json
import sys
from hashlib import sha256
from types import SimpleNamespace
from check_a011_cold_settle import BASE,COUNT,validate,disk3,settings
from check_a011_completion import terminal,START
from check_a011_lineage import read_receipt,audit_start,verify_origin,lab,R13,ORDER
from check87_cycle import AppPartitionOverlay
from check_a011_cold_rejection import REJECTED,REPORT
from check_a011_user_data import LOG


def closed(report):
    counts=report['media']['write_outcomes']
    n=counts['completed']
    if (not __debug__ or type(n)!=int or n<=0 or counts!={'started':n,'completed':n}
            or report['stop']!='guest_stopped' or report['write_scope']!='volatile'
            or report['disk_write_errors'] or any(report[k] is not None for k in ('error','fault','first_backing_error'))):
        raise ValueError('terminal controller state not clean')
    return n


def applied(report,serial,got):
    # Called only after check89_tail has reconstructed all commands including overwrites.
    n=closed(report)
    tail=got['tail']
    ticks=terminal(report,serial,got['marker_delete'])
    steps=tail['steps']
    if (got['marker'] is not None or not tail['same_chain_as_old_exe'] or
            any(got['overlay_sectors'][1:]) or not 3<len(steps)<=128 or
            [r['cmd'] for r in steps]!=list(range(tail['deleted']+1,n+1))):
        raise ValueError('incomplete or trailing write')
    recent=report['media']['recent_sector_writes']
    if recent[-len(steps):]!=[[24,START+r['sector'],1,'started'] for r in steps]:
        raise ValueError('journal and live controller disagree')
    released=[0,0]
    for i,r in enumerate(steps):
        if i==2:
            if r['owner']!='manager_backup_directory':raise ValueError('backup still present')
        else:
            if r['owner']!=('marker' if i<2 else 'manager_backup') or r['copy'] not in (0,1):
                raise ValueError('unexpected owner')
            if i<2 and (r['count']!=1 or r['copy']!=i):raise ValueError('marker not released')
            if i>2:released[r['copy']]+=r['count']
    if released!=[tail['backup_clusters']]*2:raise ValueError('pending FAT cleanup')
    return dict(commands=n,post_marker=len(steps),freed_per_fat=released,return_ticks=ticks)


def cold(report,got,volume):
    n=closed(report)
    marks=report['stock_menu']
    if (report['usb_storage'] is not None or got['overlay_sectors'][:2]!=[0,0]
            or got['marker'] is not None or not got['cold_menu'] or got['settings_count']!=18
            or set(got['changed_from_user_snapshot'])-{LOG}):
        raise ValueError('unexpected cold volume')
    observations=marks.get('settings_observations',[])
    if len(observations)<2:raise ValueError('first menu cannot close a boot')
    if (any(a['ticks']>b['ticks'] or a['writes']>b['writes']
            for a,b in zip(observations,observations[1:])) or observations[-1]['writes']!=n):
        raise ValueError('unobserved final write')
    digest=sha256(volume).hexdigest()
    validate(marks,digest)
    if settings(volume)!=observations[-1]['owned']:raise ValueError('changed allocation')
    return dict(commands=n,first_menu=marks['menu_rendered'],confirmed=marks['settings_confirmed'],
                later_writes=n-observations[0]['writes'],settings_sha256=digest)


def reread(js):
    with lab.hold(lab.STOCK,lab.MEDIA,js),lab.MEDIA.open('rb') as m,lab.STOCK.open('rb') as s:
        image=AppPartitionOverlay(m,s)
        parts=lab.disk_partition_ranges(image.read(512))
        prior={}
        for path,pin in js[:-1]:
            prior.update(lab.read_update_journal(path,parts))
        overlay=lab.read_update_journal(js[-1][0],parts)
        if not overlay or any(not BASE<=k<BASE+COUNT for k in overlay):
            raise ValueError('cold touched APP or map')
        return disk3(SimpleNamespace(image=image,first_lba=lab.DISK_START_LBA,
                                     initial_sectors=prior,overlay=overlay))


def archive():
    if not __debug__ or sys.argv[1:]:raise ValueError('read-only archived menu trial')
    rows=[]
    for cycle in ('cycle1','cycle2'):
        root,js,proof,_=audit_start('enhanced',R13,cycle)
        prior=None
        for action in ORDER:
            row,pin=read_receipt(root,action,'enhanced',R13)
            verify_origin(row,proof)
            if prior:assert {k:v for k,v in row.items() if k!=action}==prior
            prior=row
            path=root/action
            got=row[action]
            js.append((path/'writes.bin',got['pin']))
            if action.endswith('prepared'):continue
            report=json.loads((path/'report.json').read_bytes())
            if action.endswith('applied'):
                assert lab.file_hash(path/'oem.mmc')==got['tail']['trace']
                info=applied(report,(path/'oem.serial.log').read_bytes(),got)
            elif cycle=='cycle2':
                info=cold(report,got,reread(js))
            else:continue
            rows.append(dict(cycle=cycle,phase=action,receipt=pin,**info))
    rejected=root/'install-cold-first-menu-incomplete'
    assert lab.file_hash(rejected/'report.json')==REPORT and lab.file_hash(rejected/'writes.bin')==REJECTED
    bad=json.loads((rejected/'report.json').read_bytes())
    assert closed(bad)==3208
    try:cold(bad,prior['install-cold'],b'')
    except ValueError as exc:assert str(exc)=='first menu cannot close a boot'
    else:raise AssertionError('accepted incomplete cold snapshot')
    assert [r['post_marker'] for r in rows if 'post_marker' in r]==[21,21,19,23]
    return dict(version=R13,physical=False,release=False,rejected=REJECTED,rows=rows)


if __name__=='__main__':print(json.dumps(archive(),indent=2,allow_nan=False))
