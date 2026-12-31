"""PC-only .061 completion gate. Reconstruct every whole MMC cut after marker deletion."""
import json
import sys
from hashlib import sha256

from check_a011_cycle import HOME, ORDER, lab, read_disk, snapshot, verify_release
from check_a011_lineage import read_receipt, audit_start, verify_origin
from check_a011_pair import R12, R13
from check89_tail import analyze, records, RES, FAT
from oasis29_interlock import START


def terminal(report, serial, deletion):
    if (report['stop'] != 'guest_stopped' or report['write_scope'] != 'volatile' or
            report['disk_write_errors'] != 0 or any(report[k] is not None for k in
            ('error', 'fault', 'first_backing_error')) or
            serial.count(b'[INSTALL] upgrade: completed...') != 1):
        raise ValueError('no clean installer exit')
    points = report['native_installer']
    marker = points['marker_delete_return']
    status = points['apply_completion_status']
    done = points['apply_common_return_one']
    if not (marker['r0'] == done['r0'] == '0x1' and
            marker['ticks'] == deletion < status['ticks'] < done['ticks']):
        raise ValueError('incomplete or unordered installer checkpoints')
    return done['ticks'] - deletion


def cuts(volume, stream, tail, *, repeat_side=None):
    """Only call after check89_tail.analyze has verified every owner and FAT change."""
    steps = tail['steps']
    deleted = tail['deleted']
    count = 21
    if repeat_side is not None:
        from check_a011_tail_plan import before,verify
        head,marker = before(volume,repeat_side)
        count = verify(repeat_side,head,marker,tail)
    expected = [deleted+i for i in range(1,count+1)]
    if [s['cmd'] for s in steps] != expected:
        raise ValueError('missing or reordered tail')
    pending = [tail['backup_clusters']+1]*2
    backup = True
    observations = []
    for n,lba,block in records(stream):
        i = (lba-START)*512
        if not 0 <= i <= len(volume)-len(block):
            raise ValueError('outside APP')
        volume[i:i+len(block)] = block
        if n < deleted:
            continue
        if n > deleted:
            if n > expected[-1]:
                raise ValueError('unaccounted write after completion')
            step = steps[n-deleted-1]
            if i != step['sector']*512 or len(block) != 512:
                raise ValueError('wrong post-marker command')
            if step['owner'] == 'manager_backup_directory':
                if not backup or n != deleted+3:
                    raise ValueError('wrong backup directory removal')
                backup = False
            else:
                copy = step['copy']
                if (copy not in (0,1) or step['owner'] != ('marker' if backup else 'manager_backup')
                        or not 1 <= step['count'] <= pending[copy]):
                    raise ValueError('unexpected FAT release')
                pending[copy] -= step['count']
        first = RES*512
        second = first + FAT*512
        fat_equal = volume[first:second] == volume[second:second+FAT*512]
        complete = fat_equal and pending == [0,0] and not backup
        observations.append(dict(cmd=n, fats_equal=fat_equal, outstanding=pending.copy(),
                                 backup_present=backup, tail_closed=complete))
    if len(observations) != count+1 or [s['tail_closed'] for s in observations] != [False]*count+[True]:
        raise ValueError('no unique completed tail')
    return observations


def inspect(version, side, cycle='cycle1'):
    if not __debug__ or version not in (R12,R13) or side not in ('install','restore'):
        raise ValueError('reviewed virtual enhanced cycle only')
    root, base, proof, initial = audit_start('enhanced',version,cycle)
    applied, cold = side+'-applied', side+'-cold'
    report, pin = read_receipt(root,cold,'enhanced',version)
    verify_origin(report,proof)
    previous, _ = read_receipt(root,applied,'enhanced',version)
    assert previous == {k:v for k,v in report.items() if k!=cold}
    row, end = report[applied], report[cold]
    assert row['marker'] is end['marker'] is None and end['cold_menu'] is True
    assert end['raw']==row['raw'] and end['media']==row['media']
    phases = ORDER[:ORDER.index(cold)+1]
    js = base+[(root/k/'writes.bin',report[k]['pin']) for k in phases]
    assert all(p.resolve(strict=True)==p for p,_ in js)
    assert all(report[k]['overlay_sectors'][1]==0 and report[k]['settings_count']==18
               and set(report[k]['changed_from_user_snapshot'])<={'/drfish/ergpsres.log'} for k in phases)
    assert end['overlay_sectors'][0]==0
    src = root/applied
    trace = src/'oem.mmc'
    info = json.loads((src/'report.json').read_bytes())
    elapsed = terminal(info,(src/'oem.serial.log').read_bytes(),row['marker_delete'])
    assert trace.resolve(strict=True)==trace
    tail = analyze(js[:-1],row['tail']['trace'])
    assert tail==row['tail'] and tail['same_chain_as_old_exe']
    if side=='restore':
        verify_release(src/'release.json',row['release'],tail['trace'],version)
    from check_a011_pair import selection
    def inventory(folder,expected):
        path = folder/'installed.json'
        assert path.resolve(strict=True)==path and lab.file_hash(path)==expected
        return {k:bytes.fromhex(v) for k,v in json.loads(path.read_bytes()).items()}
    stock = inventory(selection(True)[1][1],report['rollback_pins'][1])
    active = inventory(HOME/f'{version}-enhanced-PC-HOLD',report['pins'][1])
    assert len(stock)==119 and len(active)==125
    with lab.hold(lab.STOCK,lab.MEDIA,js),lab.read_share(trace):
        assert lab.file_hash(trace)==tail['trace']
        if initial is not None:
            assert sha256(read_disk(base)).hexdigest()==initial['volume_sha256']
        volume = read_disk(js[:-2])
        if cycle=='cycle2':
            from check_a011_tail_plan import match_preparation
            match_preparation(report,volume,side,tail)
        with trace.open('rb') as f:
            observed = cuts(volume,f,tail,repeat_side=side if cycle=='cycle2' else None)
        assert sha256(volume).hexdigest()==row['raw']['volume_sha256']
        assert volume == read_disk(js)
        actual = snapshot(volume,'apply' if side=='install' else 'rollback',stock,active)
        assert json.loads(json.dumps(actual)) == end['raw']
    return dict(version=version,side=side,physical=False,cycle=int(cycle[-1]),cold_receipt=pin,
                **({'first_return':proof} if proof else {}),
                trace=tail['trace'],members=actual['members'],volume=actual['volume_sha256'],
                marker_return_to_installer_return_ticks=elapsed,observations=observed,
                equal_but_incomplete=sum(c['fats_equal'] for c in observed[:-1]),
                virtual_completion=True,physical_power_cut_verified=False)


if __name__=='__main__':
    if len(sys.argv) not in (3,4):raise ValueError('version and phase required')
    print(json.dumps(inspect(*sys.argv[1:]),indent=2))
